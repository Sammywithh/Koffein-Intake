"""CLI-Einstiegspunkt für Koffein-Intake (Desktop & Linux-Serverdienst)."""

from __future__ import annotations

import argparse
import os
import threading
import webbrowser

import uvicorn

from koffein_intake.api import create_app


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="koffein-intake",
        description="Plattformunabhängige Anwendung zur Koffein-Überwachung & Pharmakokinetik.",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("KOFFEIN_HOST", "127.0.0.1").strip() or "127.0.0.1",
        help="Bind-Adresse (Standard: 127.0.0.1 oder KOFFEIN_HOST)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=_env_int("KOFFEIN_PORT", 8765),
        help="HTTP-Port (Standard: 8765 oder KOFFEIN_PORT)",
    )
    parser.add_argument(
        "--data-dir",
        default=os.environ.get("KOFFEIN_DATA_DIR", "").strip() or None,
        help="Explizites Datenverzeichnis für SQLite & config.json (z. B. /var/lib/koffein-intake)",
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
        default=_env_flag("KOFFEIN_NO_BROWSER", False),
        help="Öffnet beim Start keinen Browser automatisch (oder KOFFEIN_NO_BROWSER=1)",
    )
    parser.add_argument(
        "--proxy-headers",
        action="store_true",
        default=_env_flag("KOFFEIN_PROXY_HEADERS", False),
        help="Wertet X-Forwarded-For/Proto hinter einem Reverse Proxy aus (oder KOFFEIN_PROXY_HEADERS=1)",
    )
    parser.add_argument(
        "--forwarded-allow-ips",
        default=os.environ.get("KOFFEIN_FORWARDED_ALLOW_IPS", "127.0.0.1").strip() or "127.0.0.1",
        help="Vertrauenswürdige Proxy-IPs bei --proxy-headers (Standard: 127.0.0.1)",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("KOFFEIN_LOG_LEVEL", "info").strip().lower() or "info",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        help="Uvicorn Log-Level (Standard: info oder KOFFEIN_LOG_LEVEL)",
    )
    return parser


def cli(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    app = create_app(
        portable=True if args.portable else None,
        custom_dir=args.data_dir,
    )
    url = f"http://{args.host}:{args.port}"
    print(f"Koffein-Intake gestartet unter {url}", flush=True)
    print(
        f"Datenverzeichnis ({app.state.paths.mode}): {app.state.paths.data_dir}",
        flush=True,
    )

    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=args.log_level,
        proxy_headers=args.proxy_headers,
        forwarded_allow_ips=args.forwarded_allow_ips,
        timeout_graceful_shutdown=10,
    )


if __name__ == "__main__":
    cli()
