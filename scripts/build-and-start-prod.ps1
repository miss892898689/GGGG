Set-Location (Join-Path $PSScriptRoot "..\frontend")
if (-Not (Test-Path "node_modules")) { npm install }
npm run build
Remove-Item -Recurse -Force (Join-Path $PSScriptRoot "..\backend\dist") -ErrorAction SilentlyContinue
Copy-Item -Recurse -Force (Join-Path (Get-Location) "dist") (Join-Path $PSScriptRoot "..\backend\dist")
Set-Location (Join-Path $PSScriptRoot "..\backend")
$env:PORT="8000"
python server.py
