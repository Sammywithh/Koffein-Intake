"""Tests für OS-agnostische Pfad- und Konfigurationsauflösung."""

from __future__ import annotations

from pathlib import Path

from koffein_intake.paths import load_config, resolve_app_paths, save_config


def test_standard_mode_uses_platformdirs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("KOFFEIN_PORTABLE", raising=False)
    monkeypatch.delenv("KOFFEIN_DATA_DIR", raising=False)
    paths = resolve_app_paths(portable=False, project_root=tmp_path)
    assert paths.mode == "standard"
    assert isinstance(paths.data_dir, Path)
    assert isinstance(paths.db_path, Path)
    assert paths.data_dir != (tmp_path / "data")
    assert paths.db_path.name == "koffein_intake.db"
    assert paths.config_path.name == "config.json"


def test_portable_mode_explicit(tmp_path: Path) -> None:
    paths = resolve_app_paths(portable=True, project_root=tmp_path)
    assert paths.mode == "portable"
    assert paths.data_dir == tmp_path / "data"
    assert paths.db_path == tmp_path / "data" / "koffein_intake.db"
    assert paths.data_dir.exists()


def test_portable_mode_env_and_marker_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("KOFFEIN_PORTABLE", "1")
    paths_env = resolve_app_paths(portable=None, project_root=tmp_path)
    assert paths_env.mode == "portable"
    assert paths_env.data_dir == tmp_path / "data"

    monkeypatch.delenv("KOFFEIN_PORTABLE", raising=False)
    marker = tmp_path / ".portable"
    marker.write_text("", encoding="utf-8")
    paths_marker = resolve_app_paths(portable=None, project_root=tmp_path)
    assert paths_marker.mode == "portable"


def test_config_load_and_save_roundtrip(tmp_path: Path) -> None:
    paths = resolve_app_paths(custom_dir=tmp_path / "custom_data")
    cfg = load_config(paths)
    assert cfg["enable_online_lookup"] is True
    assert paths.config_path.exists()

    updated = save_config(paths, {"enable_online_lookup": False, "llm_model": "test-model"})
    assert updated["enable_online_lookup"] is False
    reloaded = load_config(paths)
    assert reloaded["enable_online_lookup"] is False
    assert reloaded["llm_model"] == "test-model"
    # Keine temporären Dateien nach atomarem Schreiben zurücklassen
    tmp_leftovers = list(paths.data_dir.glob("*.tmp"))
    assert tmp_leftovers == []


def test_env_data_dir_override(tmp_path: Path, monkeypatch) -> None:
    server_dir = tmp_path / "var_lib_koffein"
    monkeypatch.setenv("KOFFEIN_DATA_DIR", str(server_dir))
    monkeypatch.delenv("KOFFEIN_PORTABLE", raising=False)

    paths = resolve_app_paths(portable=None, project_root=tmp_path)
    assert paths.mode == "custom"
    assert paths.data_dir == server_dir.resolve()
    assert paths.db_path == server_dir.resolve() / "koffein_intake.db"

