"""Start both local services. Ctrl+C in the terminal stops the demo."""
import os
import subprocess
import sys
import time
from pathlib import Path
import httpx
import uvicorn
import threading
from dotenv import load_dotenv

root=Path(__file__).resolve().parent
os.chdir(root)
load_dotenv()

def up(url):
    try:
        return httpx.get(url,timeout=2,trust_env=False).is_success
    except httpx.HTTPError:
        return False


def start():
    if up("http://127.0.0.1:8765/api/desk"):
        print("RecordDesk is already running at http://127.0.0.1:8765")
        return
    server=None
    url="http://127.0.0.1:8894"
    ready=url+"/health"
    if (root/".runtime/env/Scripts/hindsight-api.exe").exists() and os.getenv("HINDSIGHT_BASE_URL",url)==url:
        os.environ["HINDSIGHT_BASE_URL"]=url
        if not up(ready):
            print("Starting Hindsight on E. First startup may take several minutes.",flush=True)
            server=subprocess.Popen([sys.executable,"memory_server.py"])
            for _ in range(150):
                if up(ready): break
                if server.poll() is not None:
                    raise RuntimeError("Memory service stopped during startup")
                time.sleep(2)
            else:
                raise RuntimeError("Hindsight health check timed out")
    print("Open http://127.0.0.1:8765 in your browser.",flush=True)
    print("Customer portal http://127.0.0.1:8766",flush=True)
    portal=uvicorn.Server(uvicorn.Config("portal:app",host="127.0.0.1",port=8766,access_log=False))
    worker=threading.Thread(target=portal.run,daemon=True)
    worker.start()
    try:
        uvicorn.run("main:app",host="127.0.0.1",port=8765,access_log=False)
    finally:
        portal.should_exit=True
        worker.join(5)

if __name__=="__main__":
    start()

