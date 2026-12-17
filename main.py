"""Single-user demo server. Run one Uvicorn worker on localhost."""
import json
import os
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import agent
import policy

ROOT = Path(__file__).resolve().parent
DB = os.getenv("RECORDDESK_DB") or ROOT / "desk.sqlite"
app = FastAPI(title="RecordDesk AI")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
lock = threading.RLock()


def message(role, text, session, at, **extra):
    return dict(role=role, text=text, session=session, at=at, **extra)


def new_ticket(number, name, topic):
    return dict(id=number, key=uuid.uuid4().hex, name=name, topic=topic, messages=[],
                session=1, mood="Neutral", failed=[], fix="", handoff=False, synced=0,
                memory_start=0, updated=time.time())


def seed():
    now = time.time()
    cases = [
        ("Rahul Sharma","Connection drops","My internet is dropping every 10 minutes again. Can you help?",2),
        ("Priya Patel","Billing issue","I’ve been charged twice for this month’s plan.",8),
        ("Arjun Reddy","Slow internet","My download speed is only 15 Mbps on a 100 Mbps plan.",16),
        ("Sneha Rao","Router setup","My new router won’t connect. The power light is blinking.",31),
        ("Vikram Singh","Plan change","When will my upgraded plan be active?",54),
        ("Ananya Das","No internet","There’s no internet at home since this morning.",122),
        ("Dev Shah","Slow internet","The speed is back to normal. Thanks!",180),
        ("Meera Nair","Billing issue","I see the refund on my account now. Thanks!",290),
    ]
    tickets = []
    for i,(name,topic,question,minutes) in enumerate(cases):
        t = new_ticket(1042-i,name,topic)
        at = now - minutes*60
        t["updated"] = at
        if i == 0:
            t.update(session=2, mood="Frustrated", failed=agent.TOPICS[topic][0].copy())
            t["messages"] = [
                message("customer","My connection cuts out every ten minutes.",1,at-172800),
                message("agent","Could you restart the router and check the cables?",1,at-172720,memory=False),
                message("customer","I restarted the router and checked the cables twice. It’s still dropping. This is frustrating.",1,at-172490),
                message("customer",question,2,at-200),
                message("agent","Hi Rahul! I remember you had this issue two days ago. Is the connection still dropping after the router restart and cable check?",2,at-180,memory=True),
                message("customer","Yes, I’ve tried both twice now. It’s really frustrating.",2,at-20),
                message("agent","I’m sorry, Rahul. Let’s skip those steps this time. I recommend a fiber line diagnostic to check for a signal issue. Would you like me to flag this for a technician?",2,at,memory=True,model="Example"),
            ]
        else:
            t["messages"] = [message("customer",question,1,at)]
            if i >= 6:
                t.update(fix=agent.TOPICS[topic][1][0], mood="Positive")
        tickets.append(t)
    return tickets


def read():
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        rows = db.execute("SELECT payload FROM tickets").fetchall()
        if rows:
            return sorted([policy.refresh(json.loads(r[0])) for r in rows], key=lambda t:t['updated'], reverse=True)
        tickets = seed()
        db.executemany("INSERT INTO tickets VALUES(?,?)", [(t["id"],json.dumps(t)) for t in tickets])
        return tickets


def save(t):
    policy.refresh(t)
    t["updated"] = time.time()
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("INSERT OR REPLACE INTO tickets VALUES(?,?)", (t["id"],json.dumps(t)))
    return t


def find(tickets, number):
    for t in tickets:
        if t["id"] == number:
            return t
    raise HTTPException(404,"Ticket not found")


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Create(Input):
    name: str = Field(min_length=1,max_length=60)
    topic: str = agent.AUTO_TOPIC
    text: str = Field(min_length=1,max_length=1200)
    memory: bool = True


class Action(Input):
    action: Literal["message","session","resolve","handoff","reopen","reply","forget"]
    text: str = Field(default="", max_length=1200)
    memory: bool = True


@app.get("/api/desk")
def desk():
    with lock:
        tickets=read()
        for ticket in tickets:
            ticket["support_memory"]=agent.support_memory(ticket,ticket.get("recall",[]))
            ticket["similar_cases"]=agent.similar_cases(ticket,tickets)
        return {"tickets":tickets, "topics":agent.TOPICS, "providers":agent.config(),
                "issue_trends":agent.issue_trends(tickets)}


def respond(t, data, tickets):
    if data.action == "message":
        if not data.text:
            raise HTTPException(422,"Enter a message")
        text = data.text
        if policy.consent(t,text):
            t["handoff"] = True
        t["messages"].append(message("customer",text,t["session"],time.time()))
        agent.observe(t,text)
    else:
        if not t["messages"] or t["messages"][-1]["role"] != "customer" or t["messages"][-1]["session"] != t["session"]:
            raise HTTPException(409,"Waiting for the next customer message")
        text = t["messages"][-1]["text"]
    answer = agent.respond(t,text,data.memory,tickets)
    if answer["facts"]:
        t["recall"]=answer["facts"]
    t["messages"].append(message("agent",session=t["session"],at=time.time(),**answer))


@app.post("/api/tickets")
def create(data: Create):
    with lock:
        tickets = read()
        if data.topic not in agent.TOPICS and data.topic != agent.AUTO_TOPIC:
            raise HTTPException(422,"Choose an available category or use Auto-detect")
        classification=agent.classify(data.text,data.topic)
        t = new_ticket(max(t["id"] for t in tickets)+1,data.name,classification["topic"])
        t["classification"]=classification
        respond(t,Action(action="message",text=data.text,memory=data.memory),tickets)
        return save(t)


@app.post("/api/tickets/{number}")
def update(number: int, data: Action):
    with lock:
        tickets = read()
        t = find(tickets,number)
        if t["fix"] and data.action not in ("reopen","forget"):
            raise HTTPException(409,"Reopen this ticket first")
        if data.action in ("message","reply"):
            respond(t,data,tickets)
        elif data.action == "handoff":
            if not t["handoff"]:
                t["handoff"] = True
                t["messages"].append(message("event","Flagged for human support",t["session"],time.time()))
        elif data.action == "forget":
            try:
                agent.clear_memory(t)
            except Exception as exc:
                raise HTTPException(503,"Could not clear Hindsight memory. Try again when the memory service is available.") from exc
            t.update(failed=[],mood="Neutral",recall=[])
            t["messages"].append(message("event","AI memory cleared. The conversation transcript remains in this ticket.",t["session"],time.time()))
        elif data.action == "resolve":
            if data.text not in agent.TOPICS[t["topic"]][1]:
                raise HTTPException(422,"Select a verified resolution")
            t.update(fix=data.text,handoff=False)
            t["messages"].append(message("event","Resolved · "+data.text,t["session"],time.time()))
            if agent.config()["hindsight"]:
                try:
                    agent.hindsight(t,"What resolved the issue?")
                except Exception:
                    t["messages"][-1]["warnings"] = ["Resolution saved locally. Hindsight unavailable."]
        else:
            if data.action == "reopen" and not t["fix"]:
                raise HTTPException(409,"Ticket is already open")
            if data.action == "session" and t["messages"][-1]["session"] != t["session"]:
                raise HTTPException(409,"This session is already empty")
            t.update(fix="",session=t["session"]+1)
        return save(t)


@app.post("/api/tickets/{number}/recall")
def recall(number:int):
    if not agent.config()["hindsight"]:
        raise HTTPException(409,"Hindsight is not configured.")
    with lock:
        t=find(read(),number)
        try:
            facts=agent.hindsight(t,"Past incidents, failed checks, contact preferences, and results")
        except Exception as exc:
            raise HTTPException(503,"Hindsight did not respond. Check the local memory server.") from exc
        t["recall"]=facts
        return save(t)


@app.get("/api/tickets/{number}/compare")
def compare(number:int):
    with lock:
        tickets = read()
        t = find(tickets,number)
        text = next(m["text"] for m in reversed(t["messages"]) if m["role"]=="customer")
        return {"question":text, "off":agent.plan(t,text,False,[]),
                "on": (f"You asked to be contacted {t['preference']}." if t.get('preference') and
                policy.QUESTION.search(text) else
                agent.plan(t,text,True,agent.hints(t,tickets),t.get("recall") or agent.support_memory(t))),
                "learned":agent.support_memory(t,t.get("recall",[])),
                "similar_cases":agent.similar_cases(t,tickets)}


app.mount("/", StaticFiles(directory=ROOT/"dist",html=True,check_dir=False))

