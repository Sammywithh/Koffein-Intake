"""OS-agnostische Pfad- und Konfigurationsverwaltung via pathlib & platformdirs."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from platformdirs import user_data_path

APP_NAME = "koffein-intake"

DEFAULT_CONFIG: dict[str, Any] = {
    "enable_online_lookup": True,
    "llm_api_url": "",
    "llm_api_key": "",
    "llm_model": "gpt-4o-mini",
    "default_profile_id": None,
}


@dataclass(frozen=True)
class AppPaths:
    """Aufgelöste, plattformunabhängige Anwendungspfade."""

    mode: str
    project_root: Path
    data_dir: Path
    db_path: Path
    config_path: Path


def find_project_root() -> Path:
    """Ermittelt das Projektverzeichnis ausgehend von diesem Modul."""
    return Path(__file__).resolve().parent.parent.parent


def _is_truthy_env(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def resolve_app_paths(
    portable: bool | None = None,
    custom_dir: Path | str | None = None,
    project_root: Path | None = None,
) -> AppPaths:
    """Löst Daten-, Datenbank- und Konfigurationspfade OS-agnostisch auf.

    Priorität:
    1. ``custom_dir`` (z. B. ``--data-dir`` oder Tests)
    2. Umgebungsvariable ``KOFFEIN_DATA_DIR`` (sofern ``portable`` nicht explizit ``True``)
    3. ``portable=True`` oder ``KOFFEIN_PORTABLE=1`` oder Datei ``.portable`` im Projektordner
    4. Standard-Nutzerverzeichnis via ``platformdirs.user_data_path``
       (Linux: ``~/.local/share/koffein-intake``, Windows: ``%LOCALAPPDATA%\\koffein-intake``)
    """
    root = Path(project_root).resolve() if project_root is not None else find_project_root()

    env_data_dir = os.environ.get("KOFFEIN_DATA_DIR", "").strip()

    if custom_dir is not None:
        data_dir = Path(custom_dir).expanduser().resolve()
        mode = "custom"
    elif portable is not True and env_data_dir:
        data_dir = Path(env_data_dir).expanduser().resolve()
        mode = "custom"
    else:
        if portable is None:
            use_portable = _is_truthy_env(os.environ.get("KOFFEIN_PORTABLE")) or (
                root / ".portable"
            ).exists()
        else:
            use_portable = bool(portable)

        if use_portable:
            data_dir = root / "data"
            mode = "portable"
        else:
            data_dir = Path(user_data_path(appname=APP_NAME, appauthor=False))
            mode = "standard"

    data_dir.mkdir(parents=True, exist_ok=True)
    return AppPaths(
        mode=mode,
        project_root=root,
        data_dir=data_dir,
        db_path=data_dir / "koffein_intake.db",
        config_path=data_dir / "config.json",
    )


def load_config(paths: AppPaths) -> dict[str, Any]:
    """Lädt ``config.json`` oder erzeugt Standardwerte, falls nicht vorhanden."""
    config = dict(DEFAULT_CONFIG)
    if paths.config_path.exists():
        try:
            raw = json.loads(paths.config_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                config.update(raw)
        except (OSError, json.JSONDecodeError):
            pass
    else:
        save_config(paths, config)
    return config


def save_config(paths: AppPaths, cfg: dict[str, Any]) -> dict[str, Any]:
    """Speichert die Konfiguration atomar (Temp-Datei + fsync + os.replace) und UTF-8-kodiert."""
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    paths.data_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    tmp_path = paths.config_path.with_name(
        f".{paths.config_path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
    )
    try:
        with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, paths.config_path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
    return merged
