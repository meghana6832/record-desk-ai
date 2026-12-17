from fastapi.testclient import TestClient
from test_desk import client
import portal

ticket=dict(name="Maya",topic="Connection drops",text="My internet keeps dropping.")

def test_customer_flow(client):
    with TestClient(portal.app) as c:
        assert not c.get("/support").json()["tickets"]
        a=c.post("/support",json=ticket).json()
        assert "key" not in a and "facts" not in a["messages"][-1]
        assert a["messages"][-1]["role"]=="agent"
        path="/support/"+str(a["id"])
        b=c.post(path,json=dict(action="message",text="I tried both. Still dropping!")).json()
        assert "diagnostic" in b["messages"][-1]["text"]
        assert c.post(path,json=dict(action="session")).json()["session"]==2
        assert c.post(path,json=dict(action="handoff")).json()["status"]=="Awaiting support"
        assert client.get("/api/desk").json()["tickets"][0]["handoff"]
        client.post("/api/tickets/"+str(a["id"]),json=dict(action="resolve",text="Repair the external line"))
        assert c.get("/support").json()["tickets"][0]["status"]=="Resolved"
        assert c.post(path,json=dict(action="message",text="Hello")).status_code==409

def test_customer_isolation(client):
    with TestClient(portal.app) as c, TestClient(portal.app) as other:
        a=c.post("/support",json=ticket).json()
        path="/support/"+str(a["id"])
        assert not other.get("/support").json()["tickets"]
        assert other.post(path,json=dict(action="handoff")).status_code==404
        assert c.post(path,json=dict(action="resolve")).status_code==422
        assert c.post("/support/1042",json=dict(action="handoff")).status_code==404
        assert c.get("/api/desk").status_code==404
        assert c.get("/.env").status_code==404
        assert c.post("/support",json=ticket,headers={"origin":"http://untrusted.example"}).status_code==403
        assert c.get("/").status_code==200

def test_groq_private_storage(client,monkeypatch):
    import groq_setup as g
    import os
    if os.name!="nt":return
    class Result:
        is_success=True
        def raise_for_status(self): pass
        def json(self):return dict(choices=[dict(message=dict(content="OK"))])
    monkeypatch.setattr(g.httpx,"post",lambda *args,**kwargs:Result())
    assert not g.connect("gsk_testvalue")
    assert b"gsk_testvalue" not in g.FILE.read_bytes()
    assert g.token()=="gsk_testvalue"
    t=client.post("/api/tickets",json=ticket).json()
    assert t["messages"][-1]["model"]=="Groq"
    assert "gsk_testvalue" not in client.get("/api/desk").text

