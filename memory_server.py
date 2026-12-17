"""Launch Hindsight in a self-contained environment on the loopback interface."""
import os
from pathlib import Path
import sys
import subprocess

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / ".runtime"
model = RUNTIME / "model"
env = os.environ.copy()
for name in ("USERPROFILE","HOME","APPDATA","LOCALAPPDATA","HF_HOME","XDG_CACHE_HOME","XDG_DATA_HOME","TEMP","TMP","PG0_HOME"):
    path = RUNTIME / "data" / name.lower()
    path.mkdir(exist_ok=True,parents=True)
    env[name] = str(path)
env.update(
    PYTHONUTF8="1", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1",
    TOKENIZERS_PARALLELISM="false", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
    LITELLM_LOCAL_MODEL_COST_MAP="True",
    HINDSIGHT_API_HOST="127.0.0.1", HINDSIGHT_API_PORT="8894",
    HINDSIGHT_API_WORKERS="1", HINDSIGHT_API_MCP_ENABLED="false",
    HINDSIGHT_API_DATABASE_URL="pg0://recorddesk:56439",
    HINDSIGHT_API_LLM_PROVIDER="none", HINDSIGHT_API_ENABLE_OBSERVATIONS="false",
    HINDSIGHT_API_RERANKER_PROVIDER="rrf", HINDSIGHT_API_EMBEDDINGS_PROVIDER="onnx",
    HINDSIGHT_API_EMBEDDINGS_ONNX_MODEL_ID="sentence-transformers/all-MiniLM-L6-v2",
    HINDSIGHT_API_EMBEDDINGS_ONNX_MODEL_PATH=str(model/"model_quint8_avx2.onnx"),
    HINDSIGHT_API_EMBEDDINGS_ONNX_TOKENIZER_NAME_OR_PATH=str(model),
    HINDSIGHT_API_EMBEDDINGS_ONNX_QUERY_PREFIX="", HINDSIGHT_API_EMBEDDINGS_ONNX_PASSAGE_PREFIX="",
    HINDSIGHT_API_EMBEDDINGS_ONNX_DIMENSIONS="384", HINDSIGHT_API_EMBEDDINGS_ONNX_MAX_TOKENS="256",
    HINDSIGHT_API_WORKER_ENABLED="false",
)
scripts = RUNTIME / "env" / "Scripts"
env["PATH"]=str(scripts)+os.pathsep+env["PATH"]
env["VIRTUAL_ENV"]=str(scripts.parent)
if __name__=="__main__":
    sys.exit(subprocess.call([str(scripts/"hindsight-api.exe")], cwd=RUNTIME, env=env))

