# KATSU terugzetten naar de laatste stabiele versie (versie van vóór de update van 7 dec 2026, met KATSU Analyse) en herstarten.
#   irm https://raw.githubusercontent.com/GITCHIGO/katsu/main/deploy/terugval.ps1 | iex
# Je data (orders, logboek, instellingen in C:\katsu\config.toml) blijven onaangeroerd.
$tag = "origin/stabiel-2026-12-07"      # back-up-tak op GitHub (code van 29 nov 2026, draaide tot 7 dec)
Set-Location C:\katsu\code
Write-Host "1/2 code terugzetten naar $tag" -ForegroundColor Cyan
git fetch --quiet origin stabiel-2026-12-07
git checkout --quiet main
git reset --hard $tag
Write-Host "2/2 KATSU Live herstarten" -ForegroundColor Cyan
irm https://raw.githubusercontent.com/GITCHIGO/katsu/main/deploy/restart.ps1 | iex
Write-Host "Teruggezet naar $tag. Laat het Claude weten; voer GEEN update uit tot het probleem opgelost is." -ForegroundColor Yellow
