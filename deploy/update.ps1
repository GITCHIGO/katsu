# KATSU bijwerken op de VPS: nieuwe code ophalen en KATSU Live herstarten.
#   irm https://raw.githubusercontent.com/GITCHIGO/katsu/main/deploy/update.ps1 | iex
Set-Location C:\katsu\code
# veiligheidskopie van de toestand (orders, status) vóór elke update
$bk = "C:\katsu\backup\" + (Get-Date -Format "yyyy-MM-dd_HHmm")
New-Item -ItemType Directory -Force -Path $bk | Out-Null
Copy-Item C:\katsu\data\*.json $bk -ErrorAction SilentlyContinue
Write-Host "kopie van de toestand: $bk" -ForegroundColor DarkGray
Write-Host "1/2 code bijwerken (git pull)" -ForegroundColor Cyan
git pull
Write-Host "2/2 KATSU Live herstarten" -ForegroundColor Cyan
irm https://raw.githubusercontent.com/GITCHIGO/katsu/main/deploy/restart.ps1 | iex
