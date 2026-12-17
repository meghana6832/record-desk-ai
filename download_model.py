"""Download only the local MiniLM tokenizer and quantized ONNX weights."""
from pathlib import Path
import httpx

path = Path(__file__).resolve().parent/".runtime"/"model"
path.mkdir(parents=True,exist_ok=True)
repo = "sentence-transformers/all-MiniLM-L6-v2"
with httpx.Client(follow_redirects=True,timeout=120) as c:
    for name in ("config.json","tokenizer.json","tokenizer_config.json","vocab.txt","special_tokens_map.json","onnx/model_quint8_avx2.onnx"):
        file = path/Path(name).name
        if file.exists(): continue
        print("Downloading",name,flush=True)
        with c.stream("GET",f"https://huggingface.co/{repo}/resolve/main/{name}") as r:
            if r.status_code!=200: raise RuntimeError(f"HTTP {r.status_code} for {name}")
            tmp=file.with_suffix(".part")
            with tmp.open("wb") as f:
                for chunk in r.iter_bytes(): f.write(chunk)
            tmp.replace(file)

