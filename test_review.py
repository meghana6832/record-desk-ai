"""Regression coverage for the two issues in the Band Desktop review."""
import pytest
from fastapi.testclient import TestClient
import agent
import policy
import portal
import main
from test_desk import client,act

OLD="Please call me after 7 PM."
NEW="Correction: please call me after 8 PM instead."
QUERY="What time did I ask you to call?"
OLD_FACT="Session 1 customer: "+OLD
NEW_FACT="Session 2 customer: "+NEW


@pytest.mark.parametrize("facts",[[OLD_FACT,NEW_FACT],[NEW_FACT,OLD_FACT],[OLD_FACT],[],[OLD_FACT+"\n"+NEW_FACT]])
def test_latest_request_wins(client,monkeypatch,facts):
    monkeypatch.setenv("HINDSIGHT_BASE_URL","http://localhost:1")
    monkeypatch.setattr(agent,"hindsight",lambda *args:facts)
    assert act(client,"message",OLD)["preference"]=="after 7 PM"
    act(client,"session")
    t=act(client,"message",NEW)
    assert t["preference"]=="after 8 PM"
    assert not t["handoff"]
    act(client,"session")
    reply=act(client,"message",QUERY)["messages"][-1]
    assert "8 PM" in reply["text"] and "7 PM" not in reply["text"]
    t=client.post("/api/tickets/1042/recall").json()
    assert t["preference"]=="after 8 PM" and t["preference_recalled"]==(NEW_FACT in "\n".join(facts))
    assert "8 PM" in client.get("/api/tickets/1042/compare").json()["on"]
    assert "8 PM" not in act(client,"message",QUERY,enabled=False)["messages"][-1]["text"]
    assert main.read()[0]["preference"]=="after 8 PM"


@pytest.mark.parametrize("text",["Please call me after 7 PM.","Please explain.","Yes, the cables are connected.",
"okay, but no technician", "okayish", "Yes?", "Please", "No human needed", "Do not escalate", "Are you a human?", "Do not connect me to a human."])
def test_no_consent(client,text):
    t=act(client,"message",text)
    assert not t["handoff"]
    assert "flagged for a human" not in t["messages"][-1]["text"]


@pytest.mark.parametrize("text",["Yes, please!", "Yes", "Please escalate this ticket", "I need a human", "Connect me to a technician"])
def test_explicit_handoff(client,text):
    assert act(client,"message",text)["handoff"]


def test_offer_expires(client):
    act(client,"session")
    assert not act(client,"message","Yes please")["handoff"]
    assert not act(client,"message","Yes please",n=1041)["handoff"]


def test_previous_agent_message_cannot_set_preference(client):
    act(client,"message",OLD)
    assert act(client,"message","Actually, make it 8 PM instead.")["preference"]=="after 8 PM"
    assert act(client,"message","Did I ask you to call me after 7 PM?")["preference"]=="after 8 PM"
    t=act(client,"message","Cancel my callback.")
    assert not t["preference"]
    assert not act(client,"message",QUERY)["preference"]


def test_reject_model_invention(client,monkeypatch):
    act(client,"message",OLD)
    monkeypatch.setenv("GROQ_API_KEY","test")
    monkeypatch.setattr(agent,"groq",lambda *args:"I have escalated this. We will call you after 7 PM.")
    t=act(client,"message",NEW)
    m=t["messages"][-1]
    assert m["model"]=="Local rules" and "8 PM" in m["text"] and "7 PM" not in m["text"]
    assert not t["handoff"]


def test_customer_portal_full_flow(client):
    with TestClient(portal.app) as c:
        t=c.post("/support",json={"name":"Asha","topic":"Connection drops","text":"I tried both. Still dropping."}).json()
        url="/support/"+str(t["id"])
        def send(text):
            return c.post(url,json=dict(action="message",text=text)).json()
        assert "technician?" in t["messages"][-1]["text"]
        assert send(OLD)["status"]=="Open"
        corrected=send(NEW)
        assert corrected["status"]=="Open" and corrected["callback"]=="after 8 PM"
        c.post(url,json={"action":"session"}).raise_for_status()
        assert "8 PM" in send(QUERY)["messages"][-1]["text"]
        assert c.post(url,json={"action":"handoff"}).json()["status"]=="Awaiting support"


def test_offer_confirmation_with_preference(client):
    t=act(client,"message",OLD)
    assert t["messages"][-1]["offered_handoff"] and not t["handoff"]
    assert act(client,"message","Yes, please.")["handoff"]


def test_correction_same_turn(client):
    t=act(client,"message","Please call me after 7 PM. Actually, call me after 8 PM instead.")
    assert t["preference"]=="after 8 PM" and not t["handoff"]
    assert "8 PM" in t["messages"][-1]["text"]


@pytest.mark.parametrize("claim",["We’ll reach out at your requested time.","We will call you.","We can discuss this when we call.","Expect a callback.","We’ll run a diagnostic."])
def test_no_service_promises(claim):
    assert not policy.consistent("You requested a call after 8 PM. "+claim,"after 8 PM",False)


def test_safe_acknowledgement():
    assert policy.consistent("Your preference is after 8 PM. No appointment has been booked.","after 8 PM",False)
