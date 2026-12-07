# KATSU Live — installatie op de Windows-VPS (stappenplan)

Alles gebeurt via Extern bureaublad (RDP) op de VPS. Kopieer de commando's precies over in **PowerShell**.
Loopt iets anders dan hier staat: stop, maak een screenshot en stuur hem door.

## 0. GAMAN en GAMAN-X stoppen
1. Sluit de vensters van GAMAN en GAMAN-X (zwarte consolevensters of Python-vensters).
2. Start ze automatisch op? Open **Taakplanner** (Task Scheduler) → zoek taken met GAMAN → rechtsklik → **Uitschakelen**.
3. Laat MT5 staan; die gebruiken we opnieuw.

## 1. MT5 klaarzetten
1. Open de IC Markets-MT5 en log in op je **KATSU-demoaccount** (€5 000). Vink **Wachtwoord opslaan** aan.
2. Menu **Extra → Opties → Expert Advisors**: vink **Algoritmisch handelen toestaan** aan. Zet ook de knop
   **Algo Trading** bovenaan op groen.
3. Menu **Extra → Opties → Grafieken**: zet **Max. bars in grafiek** op **Unlimited** (KATSU heeft 24 maanden M15 nodig).
4. **Marktoverzicht**: zorg dat EURUSD, GBPUSD en XAUUSD erin staan (rechtsklik → Symbolen).
5. Laat MT5 open staan.

## 2. Python en Git controleren
```
python --version
git --version
```
- Python moet **3.11 of nieuwer** zijn (3.14 is getest en werkt). Zo niet: installeer Python van python.org (64-bit)
  en vink **Add python.exe to PATH** aan.
- Git ontbreekt? Download **Git for Windows** op https://git-scm.com/download/win ("64-bit Git for Windows Setup"),
  installeer met alle standaardopties, **sluit PowerShell en open hem opnieuw**, en controleer met `git --version`.

## 3. Code ophalen
```
mkdir C:\katsu
cd C:\katsu
git clone https://github.com/GITCHIGO/katsu.git code
cd C:\katsu\code
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-live.txt
```
(Krijg je een fout over "running scripts is disabled": eerst `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`,
antwoord **J**, en dan opnieuw.)

## 4. Instellingen (buiten de repo)
```
copy C:\katsu\code\docs\live_config_voorbeeld.toml C:\katsu\config.toml
notepad C:\katsu\config.toml
```
Vul in:
- `login`, `password`, `server` van je KATSU-demoaccount (server staat in MT5: Bestand → Inloggen).
- `terminal`: pad naar `terminal64.exe` (rechtsklik op het MT5-icoon → Bestandslocatie openen).
- `webhook`: Discord → jouw server → kanaal → ⚙ Kanaal bewerken → Integraties → Webhooks → Nieuwe webhook → URL kopiëren.
- `password` (dashboard): minstens 4 tekens, **niet** hetzelfde als een ander wachtwoord.
- `secret`: maak hem met `python -c "import secrets; print(secrets.token_hex(32))"` en plak het resultaat.
- `mode` blijft de eerste week **"loggen"**.

## 5. Controle (leest alleen, plaatst niets)
```
cd C:\katsu\code
.\.venv\Scripts\Activate.ps1
python -m katsu.live.check C:\katsu\config.toml discord
```
Onderaan moet **ALLES OK** staan, en in Discord moet een testbericht verschijnen. Stuur de uitvoer door.

## 6. Dashboard bereikbaar maken (poort 8080)
In PowerShell **als administrator**:
```
New-NetFirewallRule -DisplayName "KATSU dashboard" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```
Heeft je VPS bij TransIP een eigen firewall in het controlepaneel aan staan: zet daar ook TCP 8080 open.

## 7. Starten
```
cd C:\katsu\code
.\.venv\Scripts\Activate.ps1
python -m katsu.live.runner C:\katsu\config.toml
```
- Op je gsm: `http://<IP-van-je-VPS>:8080` → inloggen met je dashboardwachtwoord.
- Laat het venster open. **RDP sluiten met het kruisje** (niet afmelden!): dan blijven MT5 en KATSU draaien.

## 8. Automatisch starten na een herstart
Taakplanner → **Basistaak maken** → naam "KATSU Live" → **Bij aanmelden** → **Een programma starten**:
- Programma: `C:\katsu\code\.venv\Scripts\python.exe`
- Argumenten: `-m katsu.live.runner C:\katsu\config.toml`
- Beginnen in: `C:\katsu\code`
Na een herstart van de VPS (bv. Windows-update) moet je één keer inloggen via RDP; dan starten MT5 en KATSU.

### 8b. Herstart zonder jou (aanbevolen, stilstand 28 nov 2026)
MT5 heeft een aangemeld bureaublad nodig, dus "uitvoeren ook als niemand aangemeld is" werkt niet. Wel:
1. **Oorzaak nakijken:** Logboeken (Event Viewer) → Windows-logboeken → Systeem → *Huidig logboek filteren* →
   gebeurtenis-ID's `1074, 6005, 6006, 6008, 41`. Bij 1074 staat wie/wat herstartte (bv. Windows Update).
2. **Windows Update niet zelf laten herstarten:** Instellingen → Windows Update → actieve uren zo ruim mogelijk, of
   updates op handmatig. Op Windows Server: `sconfig` → Windows Update-instellingen → *Handmatig*. Installeer dan
   zelf updates in het weekend (markt dicht) en herstart bewust.
3. **Automatisch aanmelden:** download **Autologon** van Microsoft (Sysinternals), start het, vul gebruikersnaam en
   wachtwoord van de VPS zelf in en kies *Enable*. Windows bewaart het wachtwoord versleuteld. Na een herstart meldt
   Windows zich aan en start de taak "KATSU Live" (bij aanmelden) MT5 en KATSU vanzelf. Zet MT5 ook in de map
   *Opstarten* (shell:startup) als het nog niet automatisch opent.
4. Test: herstart de VPS in het weekend en kijk na ±5 min of het dashboard weer bijwerkt.

### 8c. Lotsize aanpassen (geen code)
In `C:\katsu\config.toml`: `lots = { EURUSD = 0.10, GBPUSD = 0.10, XAUUSD = 0.01 }` (max. 1,0 per pair), bewaren,
KATSU herstarten (restart.ps1). Een lopende trade houdt zijn lotsize; nieuwe orders krijgen de nieuwe. R-cijfers en de
controle veranderen niet, alleen de bedragen.

### 8d. Overstappen naar een live account
1. Open bij IC Markets een live account van **hetzelfde type** als de demo (Raw: zelfde commissie en spread, anders
   kloppen de R-cijfers niet).
2. Log in MT5 in op het live account. Pas in `config.toml` login, wachtwoord en server aan en voeg toe:
   onder `[mt5]` de regel `allow_live = true` (zonder die regel weigert KATSU een live account — bewuste beveiliging).
3. Kies de lots bewust (8c). Herstart KATSU en kijk op het dashboard naar "live" in de kop.
4. Wil je de demo ernaast laten lopen: dat vraagt een tweede KATSU en MT5 (bouwen, apart bespreken).

## 9. Na een week loggen → orders op demo
1. Kijk samen met Claude naar **Controle** (signalen live ↔ backtest).
2. Is alles in orde: zet in `C:\katsu\config.toml` `mode = "orders"`, stop KATSU (Ctrl+C) en start opnieuw (stap 7).

## 10. Bijwerken
```
cd C:\katsu\code
git pull
.\.venv\Scripts\Activate.ps1
pip install -r requirements-live.txt
```
Daarna KATSU herstarten. Open orders en trades blijven bij MT5 staan (met SL en TP) en worden na de herstart opgepikt.

## 11. Agent: verzamelaar en waakhond (docs/agent_spec.md)
1. **Privé-repo maken** op github.com: **New repository** → naam `katsu-data` → **Private** → vink
   **Add a README file** aan → Create.
2. **Kloon op de VPS** (de eerste keer opent Git een venster om in te loggen bij GitHub: inloggen, dan onthoudt
   Windows het):
   ```
   cd C:\katsu
   git clone https://github.com/GITCHIGO/katsu-data.git
   ```
3. **Config:** zet onderaan `C:\katsu\config.toml`:
   ```
   [agent]
   repo_dir = 'C:\katsu\katsu-data'
   ```
4. **Code bijwerken en testen** (KATSU mag blijven draaien; herstart hem daarna wel — Ctrl+C en opnieuw starten —
   zodat hij de hartslag schrijft):
   ```
   cd C:\katsu\code
   git pull
   .\.venv\Scripts\Activate.ps1
   python -m katsu.agent.collect C:\katsu\config.toml verzamel
   python -m katsu.agent.collect C:\katsu\config.toml waakhond
   ```
   Verwacht: `verzamel: doorgestuurd` en `waakhond: alles in orde`. Op github.com staan nu bestanden in `katsu-data`.
5. **Automatisch laten lopen** (PowerShell, gewone gebruiker — dezelfde als waarmee je inlogt):
   ```
   schtasks /Create /TN "KATSU waakhond" /SC MINUTE /MO 15 /TR "C:\katsu\code\deploy\waakhond.bat" /F
   schtasks /Create /TN "KATSU verzamel" /SC HOURLY /TR "C:\katsu\code\deploy\verzamel.bat" /F
   ```
   Elke 15 min / elk uur flitst er kort een zwart venster: dat is normaal.
6. **Toegang voor Claude:** geef de Claude-app op GitHub toegang tot `katsu-data` (github.com → Settings →
   Applications → Claude → Configure → Repository access → `katsu-data` toevoegen). Daarna zet Claude de dagelijkse
   en wekelijkse review klaar.

## 12. Terugvallen als een update misloopt
Voor elke update maakt `update.ps1` een kopie van de toestand in `C:\katsu\backup\<datum>`.
Loopt er na een update iets mis, zet dan de laatste stabiele code terug (back-up-tak `stabiel-2026-12-07` = de versie met KATSU Analyse die tot 7 dec draaide; de oudere tak `stabiel-2026-11-29` bestaat nog):
```
irm https://raw.githubusercontent.com/GITCHIGO/katsu/main/deploy/terugval.ps1 | iex
```
Orders, logboek en `config.toml` blijven onaangeroerd. Voer daarna geen update meer uit tot Claude het probleem oploste.
