Write-Host "`n=== DOCKER CLI ==="
docker --version
docker compose version

Write-Host "`n=== DOCKER CONTEXT ==="
docker context ls

Write-Host "`n=== DOCKER DAEMON ==="
docker info 2>&1 | Select-String "Containers:" -Context 0,3

Write-Host "`n=== SERVICIOS ==="
Get-Service | Where-Object { $_.Name -match "docker" } | Format-Table Name, Status, StartType -AutoSize

Write-Host "`n=== WSL ==="
wsl --status
wsl --list --verbose
