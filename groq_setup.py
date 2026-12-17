"""Private, per-Windows-user Groq connection for RecordDesk."""
import ctypes as ct
from ctypes import wintypes as w
import os
from pathlib import Path
import httpx

FILE=Path(__file__).resolve().parent/".runtime"/"groq.dpapi"
MODEL=os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
ENDPOINT="https://api.groq.com/openai/v1/chat/completions"


class Blob(ct.Structure):
    _fields_=[("size",w.DWORD),("ptr",ct.POINTER(ct.c_ubyte))]


def protect(data, encrypt):
    buf=(ct.c_ubyte*len(data)).from_buffer_copy(data)
    src=Blob(len(data),buf)
    dst=Blob()
    api=ct.windll.crypt32
    fn=api.CryptProtectData if encrypt else api.CryptUnprotectData
    if not fn(ct.byref(src),None,None,None,None,1,ct.byref(dst)):
        raise OSError("Windows credential storage failed")
    try:
        return ct.string_at(dst.ptr,dst.size)
    finally:
        ct.windll.kernel32.LocalFree(dst.ptr)


def token():
    if os.getenv("GROQ_API_KEY"):
        return os.environ["GROQ_API_KEY"]
    try:
        return protect(FILE.read_bytes(),False).decode()
    except (OSError,UnicodeError,AttributeError):
        return ""


def connect(key):
    if not key.startswith("gsk_") or not key.isascii() or any(c.isspace() for c in key):
        return "Enter the complete key from the Groq console."
    try:
        r=httpx.post(ENDPOINT,headers={"Authorization":"Bearer "+key},
                    json={"model":MODEL,"messages":[{"role":"user","content":"Reply with OK."}]},
                    timeout=25,trust_env=False)
        if not r.is_success:
            return f"Groq returned HTTP {r.status_code}. Check the key, model access and limits."
        if not r.json()["choices"][0]["message"]["content"].strip():
            return "Groq returned an empty answer. Try again."
        FILE.parent.mkdir(exist_ok=True)
        tmp=FILE.with_suffix(".tmp")
        tmp.write_bytes(protect(key.encode(),True))
        tmp.replace(FILE)
    except Exception:
        return "Could not verify or save the key. Check your connection and retry."
    return ""


def setup():
    import tkinter as tk
    from tkinter import ttk
    import threading,queue,webbrowser
    win=tk.Tk()
    win.title("RecordDesk AI | Connect Groq")
    win.geometry("500x375")
    win.resizable(False,False)
    box=ttk.Frame(win,padding=24)
    box.pack(fill="both",expand=True)
    ttk.Label(box,text="Connect Groq",font=("Segoe UI",17,"bold")).pack(anchor="w")
    ttk.Label(box,text="Use a dedicated key for RecordDesk. Windows encrypts the saved key for your account. Hindsight stays on this PC.",wraplength=440).pack(anchor="w",pady=10)
    ttk.Button(box,text="Open Groq API keys",command=lambda:webbrowser.open("https://console.groq.com/keys")).pack(anchor="w")
    field=ttk.Entry(box,show="*",width=60)
    field.pack(pady=12,fill="x")
    field.focus_set()
    ttk.Label(box,wraplength=440,text="Test and save sends a short test prompt to Groq. After setup, Groq receives messages, reply plans and recalled context. Use fictional data only.").pack(anchor="w")
    status=ttk.Label(box,text="Model: "+MODEL,wraplength=440)
    status.pack(pady=10,anchor="w")
    results=queue.Queue()
    def check():
        if results.empty():
            win.after(100,check)
            return
        error=results.get()
        status.config(text=error or "Connected. New replies will use Groq. You can close this window.")
        button.config(state="normal")
    def save():
        key=field.get().strip()
        field.delete(0,"end")
        button.config(state="disabled")
        status.config(text="Verifying with Groq…")
        threading.Thread(target=lambda:results.put(connect(key)),daemon=True).start()
        win.after(100,check)
    button=ttk.Button(box,text="Test and save",command=save)
    button.pack(anchor="e")
    win.mainloop()

if __name__=="__main__":
    setup()

