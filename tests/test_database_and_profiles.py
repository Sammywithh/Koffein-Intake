"""Tests für SQLite-Datenbank, Nutzerprofile, Physiologie und Gastmodus."""

from __future__ import annotations

from pathlib import Path

from koffein_intake.database import (
    GUEST_PROFILE_ID,
    DatabaseManager,
    GuestSessionStore,
    compute_effective_half_life,
    compute_volume_of_distribution_l,
)


def test_physiological_half_life_modifiers() -> None:
    assert compute_effective_half_life(4.5) == 4.5
    # Rauchen verkürzt Halbwertszeit deutlich (Faktor 0.65)
    smoker_hl = compute_effective_half_life(4.5, is_smoker=True)
    assert smoker_hl < 3.2
    # Orale Kontrazeptiva verlängern Halbwertszeit (Faktor 1.60)
    oc_hl = compute_effective_half_life(4.5, oral_contraceptives=True)
    assert oc_hl > 7.0
    # Manuelle Überschreibung hat Vorrang
    custom_hl = compute_effective_half_life(4.5, is_smoker=True, custom_half_life_h=6.25)
    assert custom_hl == 6.25


def test_volume_of_distribution_scales_by_weight_and_gender() -> None:
    vd_male = compute_volume_of_distribution_l("m", 80.0, 180.0, 30)
    vd_female = compute_volume_of_distribution_l("w", 80.0, 180.0, 30)
    vd_lighter = compute_volume_of_distribution_l("m", 60.0, 175.0, 30)
    assert vd_male > vd_female
    assert vd_male > vd_lighter


def test_profile_crud_and_intake_persistence(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "test.db", seed_default_profile=True)
    profiles = db.list_profiles()
    assert len(profiles) == 1

    created = db.create_profile(
        {
            "name": "Alex",
            "gender": "m",
            "weight_kg": 82.0,
            "height_cm": 182.0,
            "age": 28,
            "base_half_life_h": 4.5,
            "is_smoker": False,
        }
    )
    assert created["name"] == "Alex"
    assert created["effective_half_life_h"] == 4.5
    assert created["volume_of_distribution_l"] > 45.0

    updated = db.update_profile(created["id"], {"is_smoker": True})
    assert updated is not None
    assert updated["is_smoker"] is True
    assert updated["effective_half_life_h"] < 4.5

    intake = db.add_intake(
        created["id"],
        {
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 250.0,
            "consumed_percent": 50.0,
            "caffeine_mg": 80.0,
            "start_time_iso": "2026-11-14T10:00:00",
            "duration_minutes": 30.0,
        },
    )
    assert intake["caffeine_mg"] == 80.0
    assert len(db.list_intakes(created["id"])) == 1

    assert db.delete_intake(created["id"], intake["id"]) is True
    assert len(db.list_intakes(created["id"])) == 0
    assert db.delete_profile(created["id"]) is True


def test_guest_mode_isolation_and_save_to_db(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "guest_test.db", seed_default_profile=False)
    guest = GuestSessionStore()

    g_prof = guest.get_profile()
    assert g_prof["id"] == GUEST_PROFILE_ID
    assert g_prof["is_guest"] is True

    guest.update_profile({"weight_kg": 90.0, "gender": "m"})
    guest.add_intake(
        {
            "product_name": "Koffeintablette",
            "unit": "piece",
            "standard_size": 1.0,
            "consumed_amount": 1.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 200.0,
            "start_time_iso": "2026-11-14T09:00:00",
            "duration_minutes": 0.0,
        }
    )

    # Gastdaten bleiben ausschließlich im Speicher, SQLite ist noch leer
    assert db.list_profiles() == []
    assert len(guest.list_intakes()) == 1

    # Optionales Überführen in SQLite-Profil
    saved = guest.save_to_database(db, profile_name="Mein Profil")
    assert saved["name"] == "Mein Profil"
    assert saved["weight_kg"] == 90.0
    assert len(db.list_intakes(saved["id"])) == 1

    # Reset leert Gastmodus
    guest.reset()
    assert guest.list_intakes() == []
    assert guest.get_profile()["weight_kg"] == 75.0


def test_max_daily_dose_persistence_and_schema_migration(tmp_path: Path) -> None:
    import sqlite3

    db_file = tmp_path / "legacy.db"
    # Simuliere bestehende SQLite-DB ohne Spalte max_daily_dose_mg
    with sqlite3.connect(db_file) as conn:
        conn.execute(
            """
            CREATE TABLE profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                gender TEXT NOT NULL DEFAULT 'd',
                weight_kg REAL NOT NULL DEFAULT 75.0,
                height_cm REAL NOT NULL DEFAULT 175.0,
                age INTEGER NOT NULL DEFAULT 30,
                base_half_life_h REAL NOT NULL DEFAULT 4.5,
                is_smoker INTEGER NOT NULL DEFAULT 0,
                oral_contraceptives INTEGER NOT NULL DEFAULT 0,
                habituation TEXT NOT NULL DEFAULT 'low',
                custom_half_life_h REAL NULL,
                absorption_ka_per_h REAL NOT NULL DEFAULT 3.0,
                sleep_time TEXT NOT NULL DEFAULT '23:00',
                sleep_threshold_mg REAL NOT NULL DEFAULT 40.0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT INTO profiles (name, created_at) VALUES ('Bestandsnutzer', '2026-11-15T10:00:00')"
        )

    db = DatabaseManager(db_file, seed_default_profile=True)
    profiles = db.list_profiles()
    assert len(profiles) == 1
    assert profiles[0]["name"] == "Bestandsnutzer"
    assert profiles[0]["max_daily_dose_mg"] == 400.0

    updated = db.update_profile(profiles[0]["id"], {"max_daily_dose_mg": 300.0})
    assert updated is not None
    assert updated["max_daily_dose_mg"] == 300.0
    assert db.get_profile(profiles[0]["id"])["max_daily_dose_mg"] == 300.0


def test_sqlite_wal_mode_ping_and_since_filter(tmp_path: Path) -> None:
    import sqlite3

    db = DatabaseManager(tmp_path / "wal_test.db", seed_default_profile=True)
    assert db.ping() is True
    db.checkpoint()

    with sqlite3.connect(db.db_path) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert str(mode).lower() == "wal"

    pid = db.list_profiles()[0]["id"]
    db.add_intake(
        pid,
        {
            "product_name": "Alt",
            "unit": "ml",
            "standard_size": 250.0,
            "consumed_amount": 250.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 80.0,
            "start_time_iso": "2026-09-01T08:00:00",
            "duration_minutes": 10.0,
        },
    )
    db.add_intake(
        pid,
        {
            "product_name": "Aktuell",
            "unit": "ml",
            "standard_size": 250.0,
            "consumed_amount": 250.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 80.0,
            "start_time_iso": "2026-11-19T08:00:00",
            "duration_minutes": 10.0,
        },
    )

    assert len(db.list_intakes(pid)) == 2
    recent = db.list_intakes(pid, since_iso="2026-11-15T00:00:00")
    assert len(recent) == 1
    assert recent[0]["product_name"] == "Aktuell"


def test_update_intake_sqlite_and_guest_mode(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "update_intake.db", seed_default_profile=True)
    p1 = db.list_profiles()[0]["id"]
    p2 = db.create_profile({"name": "Zweitprofil"})["id"]

    created = db.add_intake(
        p1,
        {
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 500.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 160.0,
            "start_time_iso": "2026-11-20T09:00:00",
            "duration_minutes": 15.0,
        },
    )

    # Profil-Isolation: falsches Profil darf Eintrag nicht ändern
    assert (
        db.update_intake(
            p2,
            created["id"],
            {
                "product_name": "Manipuliert",
                "unit": "ml",
                "standard_size": 500.0,
                "consumed_amount": 250.0,
                "consumed_percent": 50.0,
                "caffeine_mg": 80.0,
                "start_time_iso": "2026-11-20T09:00:00",
                "duration_minutes": 30.0,
            },
        )
        is None
    )

    # Korrektes Profil aktualisiert Dauer, Menge und Dosis
    updated = db.update_intake(
        p1,
        created["id"],
        {
            "product_name": "Monster Energy Ultra",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 250.0,
            "consumed_percent": 50.0,
            "caffeine_mg": 80.0,
            "start_time_iso": "2026-11-20T09:15:00",
            "duration_minutes": 45.0,
            "notes": "Langsam getrunken",
        },
    )
    assert updated is not None
    assert updated["id"] == created["id"]
    assert updated["product_name"] == "Monster Energy Ultra"
    assert updated["consumed_amount"] == 250.0
    assert updated["caffeine_mg"] == 80.0
    assert updated["duration_minutes"] == 45.0
    assert updated["created_at"] == created["created_at"]

    # Gastmodus-Update
    guest = GuestSessionStore()
    g_item = guest.add_intake(
        {
            "product_name": "Espresso",
            "unit": "ml",
            "standard_size": 30.0,
            "consumed_amount": 30.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 63.0,
            "start_time_iso": "2026-11-20T08:00:00",
            "duration_minutes": 0.0,
        }
    )
    g_updated = guest.update_intake(
        g_item["id"],
        {
            "product_name": "Espresso Doppio",
            "unit": "ml",
            "standard_size": 60.0,
            "consumed_amount": 60.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 126.0,
            "start_time_iso": "2026-11-20T08:05:00",
            "duration_minutes": 10.0,
        },
    )
    assert g_updated is not None
    assert g_updated["product_name"] == "Espresso Doppio"
    assert g_updated["duration_minutes"] == 10.0
    assert guest.update_intake(9999, g_updated) is None


