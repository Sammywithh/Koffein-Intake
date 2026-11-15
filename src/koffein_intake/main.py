"""CLI-Einstiegspunkt für Koffein-Intake (Windows & Linux)."""

from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from koffein_intake.api import create_app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="koffein-intake",
        description="Plattformunabhängige Anwendung zur Koffein-Überwachung & Pharmakokinetik.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind-Adresse (Standard: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="HTTP-Port (Standard: 8765)",
    )
    parser.add_argument(
        "--portable",
        action="store_true",
        default=None,
        help="Speichert Datenbank & Konfiguration portabel im Projektordner ./data/",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Öffnet beim Start keinen Browser automatisch",
    )
    return parser


def cli(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    app = create_app(portable=True if args.portable else None)
    url = f"http://{args.host}:{args.port}"
    print(f"Koffein-Intake gestartet unter {url}")
    print(f"Datenverzeichnis ({app.state.paths.mode}): {app.state.paths.data_dir}")

    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    cli()
