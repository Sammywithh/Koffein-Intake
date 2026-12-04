# Koffein-Intake — Pharmakokinetische Überwachung & Optimierung

Eine plattformunabhängige lokale Desktop-/Web-Anwendung zur Erfassung, Überwachung und pharmakokinetischen Optimierung der Koffeineinnahme unter **Windows (10/11)** und **Linux (Debian/Ubuntu, X11 & Wayland)**.

> **Hinweis zur Entstehung (Vibecoding):** Dieses Programm ist durch Vibecoding (KI-gestützte Entwicklung) entstanden. Die Codebasis wurde KI-generiert und anschließend strukturiert auditiert, gehärtet sowie per Unit-Tests und Live-Prüfungen getestet. Die Nutzung erfolgt dennoch auf eigene Verantwortung; vor dem Einsatz auf produktiven Systemen sollte der Code nach eigenem Ermessen geprüft werden.

## Architektur & Plattformunabhängigkeit

- **Pure-Python Stack:** FastAPI + Uvicorn + Pydantic + SQLite3 + `platformdirs` + `httpx`. Keine plattformspezifischen Compiler-Abhängigkeiten oder Display-Server-Hacks (funktioniert unter Windows sowie Linux X11/Wayland identisch).
- **100 % Offline-fähige Web-UI:** Eigenständiger HTML5/CSS3/JS-Client mit interaktivem HTML5-Canvas-Pharmakokinetik-Graphen ohne externe CDN-Abhängigkeiten.
- **OS-agnostische Pfadauflösung:**
  - **Standard-Modus:** Nutzt `platformdirs.user_data_path("koffein-intake", appauthor=False)`
    - Linux: `~/.local/share/koffein-intake/`
    - Windows: `%LOCALAPPDATA%\koffein-intake\`
  - **Portable-Modus:** Aktiviert über `--portable`, Umgebungsvariable `KOFFEIN_PORTABLE=1` oder eine Datei `.portable` im Projektordner $\rightarrow$ speichert Datenbank und `config.json` unter `<project_root>/data/`.

## Installation & Start

### Windows (Batch-Datei / Eingabeaufforderung, ohne PowerShell)

Direkt per Doppelklick auf `start.bat` oder in der Eingabeaufforderung (`cmd.exe`):

```bat
start.bat
```

Für den portablen Modus (Speicherung unter `./data/`):

```bat
start.bat --portable
```

Manuelle Einrichtung über `cmd.exe`:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python run.py
```

### Linux (Debian / Ubuntu)

Direkt über das Startskript:

```bash
chmod +x start.sh
./start.sh
```

Oder manuell:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 run.py
```

### CLI-Optionen & Umgebungsvariablen

```text
python run.py [--host 127.0.0.1] [--port 8765] [--data-dir /var/lib/koffein-intake] [--portable] [--no-browser] [--proxy-headers] [--log-level info]
```

Alle Server-Parameter lassen sich auch über Umgebungsvariablen steuern (`KOFFEIN_HOST`, `KOFFEIN_PORT`, `KOFFEIN_DATA_DIR`, `KOFFEIN_NO_BROWSER`, `KOFFEIN_PROXY_HEADERS`, `KOFFEIN_FORWARDED_ALLOW_IPS`, `KOFFEIN_LOG_LEVEL`).

Oder nach `pip install -e .`:

```bash
koffein-intake --portable
```

## Serverbetrieb (Proxmox LXC / Debian 13 & systemd-Autostart)

Für den dauerhaften 24/7-Betrieb in einem **Proxmox-Container mit dem Standard-Debian-13-Template (Trixie)** ist ein idempotentes Installationsskript unter `deploy/install-debian.sh` enthalten (reines Python-Setup, kein Node.js erforderlich):

```bash
# Im Proxmox-Debian-13-Container (als root oder mit sudo):
apt-get update && apt-get install -y git
git clone https://github.com/Sammywithh/Koffein-Intake.git /tmp/koffein-src
bash /tmp/koffein-src/deploy/install-debian.sh
```

Das Skript führt vollautomatisch folgende Schritte aus:
1. Installiert benötigte Minimalpakete (`python3`, `python3-venv`, `python3-pip`, `git`, `curl`, `ca-certificates`, `sqlite3`, `rsync`).
2. Legt den unprivilegierten Systembenutzer `koffein` an und trennt Code (`/opt/koffein-intake`), Daten (`/var/lib/koffein-intake`, SQLite im WAL-Modus) und Konfiguration (`/etc/koffein-intake/koffein-intake.env`).
3. Richtet eine isolierte `.venv` (PEP-668-konform unter Debian 13) ein.
4. Installiert und aktiviert die LXC-kompatible `systemd`-Unit (`koffein-intake.service`) per `systemctl enable --now`, sodass der Dienst nach jedem Container- oder Server-Neustart automatisch startet.
5. Verifiziert den laufenden Dienst über `GET /healthz`.

### Betriebs-, Update- & Backup-Befehle

```bash
# Status & Live-Logs
systemctl status koffein-intake
journalctl -u koffein-intake -f

# Healthcheck (z. B. für Uptime Kuma / Monitoring)
curl http://127.0.0.1:8765/healthz

# Update (behält /var/lib/koffein-intake und /etc/koffein-intake/koffein-intake.env bei)
git -C /tmp/koffein-src pull && bash /tmp/koffein-src/deploy/install-debian.sh

# Konsistentes SQLite-Online-Backup im laufenden Betrieb (WAL-sicher)
sqlite3 /var/lib/koffein-intake/koffein_intake.db ".backup '/var/lib/koffein-intake/backup.db'"

# Saubere Deinstallation (behält /var/lib/koffein-intake aus Sicherheitsgründen)
bash /opt/koffein-intake/deploy/install-debian.sh --uninstall
```

Für den Betrieb hinter einem Reverse Proxy (Nginx, Caddy, Traefik) kann in `/etc/koffein-intake/koffein-intake.env` einfach `KOFFEIN_HOST=127.0.0.1` und `KOFFEIN_PROXY_HEADERS=1` gesetzt und der Dienst mit `systemctl restart koffein-intake` neu gestartet werden.

## Kernfunktionen

1. **Nutzerprofile & Gastmodus (SQLite):**
   - Anlegen, Bearbeiten und Löschen persistenter Profile in SQLite sowie schneller **Gastmodus** komplett im Arbeitsspeicher (ohne Speicherzwang, optional als Profil speicherbar).
   - Physiologische Parameter: Geschlecht, Gewicht (kg), Größe (cm), Alter, Basis-Halbwertszeit (Standard `4.5 h`) sowie Modifikatoren (Raucherstatus $\times 0.65$, orale Kontrazeptiva $\times 1.60$, Gewöhnung, manueller Override).
   - Berechnung der aktiven Koffeinmenge (`mg`) und der geschätzten Plasmakonzentration (`mg/l`) über das geschlechts- und körperbaubasierte Verteilungsvolumen $V_d$.

2. **Intelligente Produkterfassung & Auto-Recherche:**
   - Freitextsuche mit lokalem SQLite-Cache (>30 vorbefüllte Produkte wie *Monster Energy*, *Kaffeeweißer*, *Koffeintablette*, *Club-Mate*, *Red Bull*, *Espresso*).
   - Mehrstufige Auto-Recherche: Lokaler Cache $\rightarrow$ OpenFoodFacts REST API $\rightarrow$ optionaler LLM-Lookup (konfigurierbar in `config.json` oder über `OPENAI_API_KEY`) $\rightarrow$ intelligente Heuristik-Engine.
   - Jederzeit manuelle Korrektur von Standardgröße und Koffeingehalt inkl. dauerhafter Cache-Speicherung.

3. **Getrennte Mengenerfassung & Zeitfenster:**
   - Trennung zwischen Produkt-Standardgröße (z. B. `500 ml`) und tatsächlich konsumierter Menge per Schnellwahl (`25 %`, `50 %`, `75 %`, `100 %`) oder exakter Eingabe (`ml` / `g` / `Stück`).
   - Einnahme-Startzeit und Konsumdauer (`0 Min.` Bolus vs. z. B. `30 Min.` Trinkintervall).

4. **Pharmakokinetik-Engine & Optimierer:**
   - Diskretisierte **Bateman-Funktion** (Resorption $k_a$ + Elimination $k_e$, aufgeteilt über die Konsumdauer $\Delta T$ in Teil-Boli) und lineare Superposition mehrerer Einnahmen.
   - **Optimierungs-Rechner:**
     - **(a) Peak-Cap:** Frühestmöglicher Startzeitpunkt, um knapp unter dem bisherigen Tages-Peak zu bleiben (plus maximal erlaubte Teilmenge, falls 100 % den Peak überschreiten).
     - **(b) Schlafenszeit-Zielwert:** Prüfung auf Einhaltung des Zielwerts (z. B. `40 mg`) zur Schlafenszeit, spätestmöglicher Startzeitpunkt (Deadline), Abbauzeitpunkt und maximal erlaubte Dosis.

## Tests ausführen

```bash
python -m pytest -v
```
