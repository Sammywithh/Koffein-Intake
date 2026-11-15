# Koffein-Intake — Pharmakokinetische Überwachung & Optimierung

Eine plattformunabhängige lokale Desktop-/Web-Anwendung zur Erfassung, Überwachung und pharmakokinetischen Optimierung der Koffeineinnahme unter **Windows (10/11)** und **Linux (Debian/Ubuntu, X11 & Wayland)**.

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

### CLI-Optionen

```text
python run.py [--host 127.0.0.1] [--port 8765] [--portable] [--no-browser]
```

Oder nach `pip install -e .`:

```bash
koffein-intake --portable
```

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
