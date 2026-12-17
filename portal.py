"""Loopback-only customer API. The agent workspace runs on a separate origin."""
from hashlib import sha256
from pathlib import Path
import secrets
from typing import Literal
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import Field
import main
import agent

app=FastAPI(title="RecordDesk Customer Support",docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost","testserver"])


@app.middleware("http")
async def local_only(request:Request,call_next):
    origin=request.headers.get("origin")
    if origin and origin!=f"{request.url.scheme}://{request.url.netloc}":
        return Response(status_code=403)
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["Content-Security-Policy"]="default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response


def owner(request,response):
    raw=request.cookies.get("rd_customer")
    if not raw or len(raw)!=43:
        raw=secrets.token_urlsafe(32)
        response.set_cookie("rd_customer",raw,httponly=True,samesite="strict",path="/support",max_age=2592000)
    return sha256(raw.encode()).hexdigest()


def public(t):
    fields=("id","name","topic","session","updated")
    return {**{k:t[k] for k in fields},
            "classification":t.get("classification"),
            "callback":t.get("preference",""),
            "memory_cleared":bool(t.get("memory_start",0)),
            "status":"Resolved" if t["fix"] else "Awaiting support" if t["handoff"] else "Open",
            "messages":[{k:m[k] for k in ("text","at","role","session","model","warnings") if k in m} for m in t["messages"]]}


class Complaint(main.Input):
    name: str=Field(min_length=1,max_length=60)
    topic: str=agent.AUTO_TOPIC
    text: str=Field(min_length=1,max_length=1200)


class Followup(main.Input):
    action: Literal["message","session","handoff","forget"]
    text: str=Field(default="",max_length=1200)


@app.get("/support")
def inbox(request:Request,response:Response):
    uid=owner(request,response)
    with main.lock:
        return dict(tickets=[public(t) for t in main.read() if t.get("owner")==uid],
                    topics=list(agent.TOPICS),groq=agent.config()["groq"])


@app.post("/support")
def submit(data:Complaint,request:Request,response:Response):
    if data.topic not in agent.TOPICS and data.topic != agent.AUTO_TOPIC:
        raise HTTPException(422,"Unknown category")
    with main.lock:
        tickets=main.read()
        classification=agent.classify(data.text,data.topic)
        t=main.new_ticket(max(a["id"] for a in tickets)+1,data.name,classification["topic"])
        t["classification"]=classification
        t["owner"]=owner(request,response)
        main.respond(t,main.Action(action="message",text=data.text),tickets)
        return public(main.save(t))


@app.post("/support/{number}")
def followup(number:int,data:Followup,request:Request,response:Response):
    uid=owner(request,response)
    with main.lock:
        t=main.find(main.read(),number)
        if t.get("owner")!=uid:
            raise HTTPException(404,"Ticket not found")
        return public(main.update(number,main.Action(action=data.action,text=data.text)))


app.mount("/",StaticFiles(directory=Path(__file__).parent/"customer-dist",html=True,check_dir=False))

