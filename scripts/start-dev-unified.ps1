Set-Location (Join-Path $PSScriptRoot "..\backend")
$env:PORT="8001"
Start-Process -NoNewWindow -FilePath "python" -ArgumentList "server.py" -WorkingDirectory (Get-Location)
Start-Sleep -Seconds 1
Set-Location (Join-Path $PSScriptRoot "..\frontend")
if (-Not (Test-Path "node_modules")) { npm install }
node node_modules/vite/bin/vite.js --port 8000
