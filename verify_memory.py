"""End-to-end check against a real local Hindsight server. Synthetic data only."""
import os
from pathlib import Path
import tempfile
from fastapi.testclient import TestClient
import agent
import main

def verify():
    os.environ["HINDSIGHT_BASE_URL"]="http://127.0.0.1:8894"
    os.environ.pop("HINDSIGHT_API_KEY",None)
    os.environ.pop("GROQ_API_KEY",None)
    agent.groq_setup.token=lambda:""
    with tempfile.TemporaryDirectory() as tmp:
        main.DB=Path(tmp)/"test.sqlite"
        with TestClient(main.app) as c:
            def ask(action,text="",memory=True,number=1042):
                result=c.post(f"/api/tickets/{number}",json=dict(action=action,text=text,memory=memory))
                result.raise_for_status()
                return result.json()
            t=ask("message","Please call me after 6 PM.")
            m=t["messages"][-1]
            if m["warnings"]:
                # Surface server errors directly for troubleshooting.
                agent.hindsight(t,"What is the preferred callback time?")
            print("Retained and retrieved",len(m["facts"]),"memory chunk(s)",flush=True)
            assert m["facts"],m["warnings"]
            ask("session")
            a=ask("message","What time did I ask you to call?")["messages"][-1]
            print(a["text"],flush=True)
            assert "after 6 PM" in a["text"] and any("6 PM" in f for f in a["facts"])
            b=ask("message","What time did I ask you to call?",False)["messages"][-1]
            assert not b["facts"] and "6 PM" not in b["text"]
            other=ask("message","What time did I ask you to call?",number=1041)["messages"][-1]
            assert other["facts"] and all("6 PM" not in f for f in other["facts"])
            print("PASS: live retain, cross-session recall, memory-off and separate customer banks.")

if __name__=="__main__":
    verify()

