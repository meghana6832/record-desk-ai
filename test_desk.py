import pytest
from fastapi.testclient import TestClient
import main
import agent


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB",tmp_path/"test.sqlite")
    monkeypatch.setattr(agent.groq_setup,"FILE",tmp_path/"unused")
    for key in ("GROQ_API_KEY","HINDSIGHT_BASE_URL","HINDSIGHT_API_KEY"):
        monkeypatch.delenv(key,raising=False)
    with TestClient(main.app) as c:
        yield c


def act(client, action, text="", n=1042, enabled=True):
    r=client.post(f"/api/tickets/{n}",json=dict(action=action,text=text,memory=enabled))
    assert r.status_code==200, r.text
    return r.json()


def test_inbox_and_comparison(client):
    assert len(client.get("/api/desk").json()["tickets"])==8
    pair=client.get("/api/tickets/1042/compare").json()
    assert "restart the router" in pair["off"]
    assert "diagnostic" in pair["on"]


def test_sessions(client):
    t=act(client,"session")
    assert t["session"]==3 and len(t["failed"])==2
    reply=act(client,"message","It happened again")["messages"][-1]
    assert "diagnostic" in reply["text"]
    assert main.read()[0]["messages"][-1]==reply


def test_no_memory(client):
    m=act(client,"message","Same issue",enabled=False)["messages"][-1]
    assert "restart the router" in m["text"]
    assert not m["memory"] and not m["facts"]


def test_privacy_and_resolution(client):
    act(client,"message","Contact address private@example.com")
    t=act(client,"resolve","Replace the fiber connector")
    assert t["fix"]
    r=client.post("/api/tickets",json=dict(name="Asha",topic="Connection drops",text="My internet keeps dropping"))
    assert r.status_code==200
    assert "fiber connector" in r.text and "private@example.com" not in r.text and "Rahul" not in r.text
    assert not act(client,"reopen")["fix"]


def test_handoff(client):
    assert act(client,"message","Yes please")["handoff"]
    assert act(client,"handoff",n=1040)["handoff"]


def test_failure_detection(client):
    a=act(client,"message","I tried the speed test already. I'm frustrated.",n=1040)
    assert a["failed"]==["Run a speed test"] and a["mood"]=="Frustrated"
    b=act(client,"message","I haven't tried checking the cables yet",n=1039)
    assert not b["failed"]


def test_generate(client):
    assert act(client,"reply",n=1041)["messages"][-1]["role"]=="agent"
    assert client.post("/api/tickets/1041",json={"action":"reply"}).status_code==409


def test_validation(client):
    for payload in [dict(action="message",text="   "),dict(action="resolve",text="Unapproved fix"),dict(action="other")]:
        assert client.post("/api/tickets/1042",json=payload).status_code==422
    assert client.post("/api/tickets/101",json={"action":"reply"}).status_code==404


def test_cloud_failure(client,monkeypatch):
    def fail(*args): raise TimeoutError()
    monkeypatch.setenv("HINDSIGHT_BASE_URL","http://localhost:1")
    monkeypatch.setenv("GROQ_API_KEY","test")
    monkeypatch.setattr(agent,"hindsight",fail)
    monkeypatch.setattr(agent,"groq",fail)
    m=act(client,"message","Still dropping")["messages"][-1]
    assert len(m["warnings"])==2 and "diagnostic" in m["text"]


def test_memory_passed_to_model(client,monkeypatch):
    monkeypatch.setenv("HINDSIGHT_BASE_URL","http://localhost:1")
    monkeypatch.setenv("GROQ_API_KEY","test")
    monkeypatch.setattr(agent,"hindsight",lambda t,text:["Customer prefers email"])
    monkeypatch.setattr(agent,"groq",lambda text,plan,facts: facts[0]+" reply")
    m=act(client,"message","Another problem")["messages"][-1]
    assert m["text"]=="Customer prefers email reply Would you like me to flag this for a technician?"
    assert m["model"]=="Groq" and m["offered_handoff"]


def test_static_routes(client):
    assert "RecordDesk" in client.get("/").text
    assert client.get("/.env").status_code==404

