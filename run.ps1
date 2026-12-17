$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
if (!(Test-Path .venv\Lib\site-packages\hindsight_client)) {
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE) { throw 'Dependency installation failed' }
}
if (!(Test-Path node_modules\esbuild)) { npm.cmd ci }
node build.mjs
if ($LASTEXITCODE) { throw 'Frontend build failed' }
.\.venv\Scripts\python.exe start.py
