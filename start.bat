@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Erstelle virtuelle Python-Umgebung .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo Fehler: Python wurde nicht gefunden oder venv konnte nicht erstellt werden.
        pause
        exit /b 1
    )
    echo Installiere Abhaengigkeiten aus requirements.txt...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Fehler beim Installieren der Abhaengigkeiten.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" run.py %*
if errorlevel 1 (
    echo.
    echo Koffein-Intake wurde mit einem Fehler beendet.
    pause
    exit /b 1
)
