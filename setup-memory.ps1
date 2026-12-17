$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt uv
if ($LASTEXITCODE) {throw 'App setup failed'}
$env:UV_CACHE_DIR="$PWD\.runtime\cache"
if (!(Test-Path .runtime\env\Scripts\python.exe)) {
    .\.venv\Scripts\uv.exe venv .runtime\env --python .venv\Scripts\python.exe
}
.\.venv\Scripts\uv.exe pip install --python .runtime\env\Scripts\python.exe 'hindsight-api-slim[embedded-db,local-onnx]==1.3.2'
if ($LASTEXITCODE) {throw 'Hindsight install failed'}
.\.venv\Scripts\python.exe download_model.py
if ($LASTEXITCODE) {throw 'Model download failed'}
npm.cmd ci
node build.mjs
if ($LASTEXITCODE) {throw 'App build failed'}

