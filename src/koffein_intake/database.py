"""SQLite-Persistenz, physiologische Berechnung, Nutzerprofile und In-Memory-Gastmodus."""

from __future__ import annotations

import math
import re
import sqlite3
import threading
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

GUEST_PROFILE_ID = -1

DEFAULT_PROFILE_VALUES: dict[str, Any] = {
    "name": "Standardprofil",
    "gender": "d",
    "weight_kg": 75.0,
    "height_cm": 175.0,
    "age": 30,
    "base_half_life_h": 4.5,
    "is_smoker": False,
    "oral_contraceptives": False,
    "habituation": "low",
    "custom_half_life_h": None,
    "absorption_ka_per_h": 3.0,
    "sleep_time": "23:00",
    "sleep_threshold_mg": 40.0,
    "max_daily_dose_mg": 400.0,
}

HABITUATION_MULTIPLIERS: dict[str, float] = {
    "low": 1.0,
    "medium": 0.95,
    "high": 0.90,
}

GENDER_VD_FACTORS: dict[str, float] = {
    "m": 0.65,
    "w": 0.55,
    "d": 0.60,
}


def normalize_product_name(name: str) -> str:
    """Normalisiert Produktnamen für konsistentes Cache-Matching."""
    cleaned = re.sub(r"\s+", " ", name.strip().lower())
    return cleaned


def compute_effective_half_life(
    base_half_life_h: float = 4.5,
    is_smoker: bool = False,
    oral_contraceptives: bool = False,
    habituation: str = "low",
    custom_half_life_h: float | None = None,
) -> float:
    """Berechnet die effektive Koffein-Halbwertszeit in Stunden.

    Falls ``custom_half_life_h`` gesetzt (> 0) ist, hat der manuelle Wert Vorrang.
    Andernfalls werden physiologische Modifikatoren (Raucherstatus, orale Kontrazeptiva,
    Gewöhnung) auf den Basiswert (Standard 4,5 h) angewendet.
    """
    if custom_half_life_h is not None and float(custom_half_life_h) > 0:
        val = max(1.0, min(16.0, float(custom_half_life_h)))
        return round(val, 2)

    t_half = max(1.0, float(base_half_life_h))
    if is_smoker:
        t_half *= 0.65
    if oral_contraceptives:
        t_half *= 1.60
    t_half *= HABITUATION_MULTIPLIERS.get(habituation, 1.0)
    t_half = max(1.0, min(16.0, t_half))
    return round(t_half, 2)


def compute_volume_of_distribution_l(
    gender: str = "d",
    weight_kg: float = 75.0,
    height_cm: float = 175.0,
    age: int = 30,
) -> float:
    """Schätzt das Verteilungsvolumen V_d (Liter) für Koffein aus Geschlecht, Gewicht, Größe und Alter.

    Männer ~0,65 l/kg, Frauen ~0,55 l/kg, Divers/Standard ~0,60 l/kg mit
    moderater Korrektur für BMI (Körperwasseranteil) und Alter.
    """
    weight = max(25.0, float(weight_kg))
    height_m = max(1.0, float(height_cm) / 100.0)
    age_val = max(10, int(age))

    base_vd_per_kg = GENDER_VD_FACTORS.get(gender, 0.60)
    bmi = weight / (height_m * height_m)
    bmi_factor = max(0.85, min(1.10, 1.0 - 0.004 * (bmi - 22.0)))
    age_factor = max(0.90, min(1.0, 1.0 - 0.001 * max(0, age_val - 30)))

    vd_l = weight * base_vd_per_kg * bmi_factor * age_factor
    vd_l = max(15.0, min(150.0, vd_l))
    return round(vd_l, 2)


def enrich_profile(raw: dict[str, Any]) -> dict[str, Any]:
    """Ergänzt ein Profil-Dict um berechnete pharmakokinetische Kenngrößen."""
    profile = dict(raw)
    profile["is_smoker"] = bool(profile.get("is_smoker", False))
    profile["oral_contraceptives"] = bool(profile.get("oral_contraceptives", False))
    profile["is_guest"] = int(profile.get("id", 0)) == GUEST_PROFILE_ID

    eff_t_half = compute_effective_half_life(
        base_half_life_h=float(profile.get("base_half_life_h", 4.5)),
        is_smoker=profile["is_smoker"],
        oral_contraceptives=profile["oral_contraceptives"],
        habituation=str(profile.get("habituation", "low")),
        custom_half_life_h=profile.get("custom_half_life_h"),
    )
    vd_l = compute_volume_of_distribution_l(
        gender=str(profile.get("gender", "d")),
        weight_kg=float(profile.get("weight_kg", 75.0)),
        height_cm=float(profile.get("height_cm", 175.0)),
        age=int(profile.get("age", 30)),
    )
    profile["effective_half_life_h"] = eff_t_half
    profile["volume_of_distribution_l"] = vd_l
    profile["ke_per_h"] = round(math.log(2.0) / eff_t_half, 4)
    raw_max_daily = profile.get("max_daily_dose_mg")
    profile["max_daily_dose_mg"] = round(
        max(25.0, float(raw_max_daily if raw_max_daily is not None else 400.0)), 1
    )
    return profile


def _now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


class DatabaseManager:
    """Thread-sichere SQLite-Verwaltung für Profile, Produkt-Cache und Einnahmen."""

    def __init__(self, db_path: Path | str, seed_default_profile: bool = True) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema(seed_default_profile=seed_default_profile)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout = 10000;")
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def ping(self) -> bool:
        """Prüft die Erreichbarkeit der SQLite-Datenbank (z. B. für /healthz)."""
        try:
            with self._lock, self._connect() as conn:
                row = conn.execute("SELECT 1").fetchone()
            return row is not None and int(row[0]) == 1
        except sqlite3.Error:
            return False

    def checkpoint(self) -> None:
        """Führt beim geordneten Herunterfahren einen passiven WAL-Checkpoint aus."""
        try:
            with self._lock, self._connect() as conn:
                conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
        except sqlite3.Error:
            pass

    def _init_schema(self, seed_default_profile: bool) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS profiles (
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
                    max_daily_dose_mg REAL NOT NULL DEFAULT 400.0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    normalized_name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL DEFAULT 'Getränk',
                    unit TEXT NOT NULL DEFAULT 'ml',
                    standard_size REAL NOT NULL DEFAULT 250.0,
                    caffeine_per_100 REAL NOT NULL DEFAULT 0.0,
                    caffeine_per_standard_unit REAL NOT NULL DEFAULT 0.0,
                    source TEXT NOT NULL DEFAULT 'manual',
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS intakes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    product_id INTEGER NULL,
                    product_name TEXT NOT NULL,
                    unit TEXT NOT NULL DEFAULT 'ml',
                    standard_size REAL NOT NULL,
                    consumed_amount REAL NOT NULL,
                    consumed_percent REAL NOT NULL,
                    caffeine_mg REAL NOT NULL,
                    start_time_iso TEXT NOT NULL,
                    duration_minutes REAL NOT NULL DEFAULT 0.0,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
                    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_products_norm ON products(normalized_name);
                CREATE INDEX IF NOT EXISTS idx_intakes_profile_time
                    ON intakes(profile_id, start_time_iso);
                """
            )
            profile_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(profiles)").fetchall()
            }
            if "max_daily_dose_mg" not in profile_cols:
                conn.execute(
                    "ALTER TABLE profiles ADD COLUMN max_daily_dose_mg REAL NOT NULL DEFAULT 400.0"
                )
            if seed_default_profile:
                count = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
                if count == 0:
                    self._insert_profile_row(conn, DEFAULT_PROFILE_VALUES)

    @staticmethod
    def _insert_profile_row(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
        merged = dict(DEFAULT_PROFILE_VALUES)
        merged.update(data)
        cur = conn.execute(
            """
            INSERT INTO profiles (
                name, gender, weight_kg, height_cm, age,
                base_half_life_h, is_smoker, oral_contraceptives,
                habituation, custom_half_life_h, absorption_ka_per_h,
                sleep_time, sleep_threshold_mg, max_daily_dose_mg, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(merged["name"]).strip() or "Profil",
                str(merged["gender"]),
                float(merged["weight_kg"]),
                float(merged["height_cm"]),
                int(merged["age"]),
                float(merged["base_half_life_h"]),
                1 if merged["is_smoker"] else 0,
                1 if merged["oral_contraceptives"] else 0,
                str(merged["habituation"]),
                float(merged["custom_half_life_h"])
                if merged.get("custom_half_life_h") not in (None, "", 0)
                else None,
                float(merged["absorption_ka_per_h"]),
                str(merged["sleep_time"]),
                float(merged["sleep_threshold_mg"]),
                float(merged.get("max_daily_dose_mg") or 400.0),
                _now_iso(),
            ),
        )
        return int(cur.lastrowid)

    # ------------------------------------------------------------------
    # Profiles
    # ------------------------------------------------------------------
    def list_profiles(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM profiles ORDER BY id ASC").fetchall()
        return [enrich_profile(dict(row)) for row in rows]

    def get_profile(self, profile_id: int) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        return enrich_profile(dict(row)) if row is not None else None

    def create_profile(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            new_id = self._insert_profile_row(conn, data)
            row = conn.execute("SELECT * FROM profiles WHERE id = ?", (new_id,)).fetchone()
        assert row is not None
        return enrich_profile(dict(row))

    def update_profile(self, profile_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM profiles WHERE id = ?", (profile_id,)
            ).fetchone()
            if existing is None:
                return None

            merged = dict(existing)
            for key, value in data.items():
                if key in DEFAULT_PROFILE_VALUES and value is not None:
                    merged[key] = value
                elif key == "custom_half_life_h":
                    merged[key] = value

            custom_hl = merged.get("custom_half_life_h")
            if custom_hl in ("", 0):
                custom_hl = None
            elif custom_hl is not None:
                custom_hl = float(custom_hl)

            conn.execute(
                """
                UPDATE profiles SET
                    name = ?,
                    gender = ?,
                    weight_kg = ?,
                    height_cm = ?,
                    age = ?,
                    base_half_life_h = ?,
                    is_smoker = ?,
                    oral_contraceptives = ?,
                    habituation = ?,
                    custom_half_life_h = ?,
                    absorption_ka_per_h = ?,
                    sleep_time = ?,
                    sleep_threshold_mg = ?,
                    max_daily_dose_mg = ?
                WHERE id = ?
                """,
                (
                    str(merged["name"]).strip() or "Profil",
                    str(merged["gender"]),
                    float(merged["weight_kg"]),
                    float(merged["height_cm"]),
                    int(merged["age"]),
                    float(merged["base_half_life_h"]),
                    1 if merged["is_smoker"] else 0,
                    1 if merged["oral_contraceptives"] else 0,
                    str(merged["habituation"]),
                    custom_hl,
                    float(merged["absorption_ka_per_h"]),
                    str(merged["sleep_time"]),
                    float(merged["sleep_threshold_mg"]),
                    float(merged.get("max_daily_dose_mg") or 400.0),
                    profile_id,
                ),
            )
            updated = conn.execute(
                "SELECT * FROM profiles WHERE id = ?", (profile_id,)
            ).fetchone()
        assert updated is not None
        return enrich_profile(dict(updated))

    def delete_profile(self, profile_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Products Cache
    # ------------------------------------------------------------------
    def seed_products_if_missing(self, items: list[dict[str, Any]]) -> int:
        inserted = 0
        now = _now_iso()
        with self._lock, self._connect() as conn:
            # Alte fehlerhafte "Booster"-Heuristik-Einträge (fälschlich als g-Pulver) bereinigen
            conn.execute(
                """
                DELETE FROM products
                WHERE source = 'heuristic'
                  AND unit = 'g'
                  AND normalized_name LIKE '%booster%'
                  AND normalized_name NOT LIKE '%pulver%'
                  AND normalized_name NOT LIKE '%powder%'
                  AND normalized_name NOT LIKE '%pre%'
                  AND normalized_name NOT LIKE '%scoop%'
                """
            )
            for item in items:
                norm = normalize_product_name(item["name"])
                existing = conn.execute(
                    "SELECT id, source FROM products WHERE normalized_name = ?", (norm,)
                ).fetchone()
                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO products (
                            name, normalized_name, category, unit, standard_size,
                            caffeine_per_100, caffeine_per_standard_unit,
                            source, notes, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["name"],
                            norm,
                            item.get("category", "Getränk"),
                            item.get("unit", "ml"),
                            float(item["standard_size"]),
                            float(item["caffeine_per_100"]),
                            float(item["caffeine_per_standard_unit"]),
                            item.get("source", "seed"),
                            item.get("notes", ""),
                            now,
                        ),
                    )
                    inserted += 1
                elif existing["source"] == "heuristic":
                    conn.execute(
                        """
                        UPDATE products
                        SET name = ?, category = ?, unit = ?, standard_size = ?,
                            caffeine_per_100 = ?, caffeine_per_standard_unit = ?,
                            source = ?, notes = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            item["name"],
                            item.get("category", "Getränk"),
                            item.get("unit", "ml"),
                            float(item["standard_size"]),
                            float(item["caffeine_per_100"]),
                            float(item["caffeine_per_standard_unit"]),
                            item.get("source", "seed"),
                            item.get("notes", ""),
                            now,
                            existing["id"],
                        ),
                    )
                    inserted += 1
        return inserted

    def list_products(self, query: str = "", limit: int = 50) -> list[dict[str, Any]]:
        norm_q = normalize_product_name(query)
        with self._lock, self._connect() as conn:
            if not norm_q:
                rows = conn.execute(
                    "SELECT * FROM products ORDER BY name ASC LIMIT ?", (limit,)
                ).fetchall()
            else:
                like_pattern = f"%{norm_q}%"
                rows = conn.execute(
                    """
                    SELECT * FROM products
                    WHERE normalized_name LIKE ? OR LOWER(category) LIKE ?
                    ORDER BY
                        CASE WHEN normalized_name = ? THEN 0
                             WHEN normalized_name LIKE ? THEN 1
                             ELSE 2 END,
                        name ASC
                    LIMIT ?
                    """,
                    (like_pattern, like_pattern, norm_q, f"{norm_q}%", limit),
                ).fetchall()
        return [dict(row) for row in rows]

    def get_product(self, product_id: int) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return dict(row) if row is not None else None

    def get_product_by_name(self, name: str) -> dict[str, Any] | None:
        norm = normalize_product_name(name)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE normalized_name = ?", (norm,)
            ).fetchone()
        return dict(row) if row is not None else None

    def upsert_product(self, data: dict[str, Any]) -> dict[str, Any]:
        name = str(data["name"]).strip()
        norm = normalize_product_name(name)
        if not norm:
            raise ValueError("Produktname darf nicht leer sein.")
        unit = str(data.get("unit", "ml"))
        standard_size = max(0.01, float(data.get("standard_size", 250.0)))

        # Konsistenz zwischen pro-100 und pro-Standardeinheit sicherstellen
        caffeine_per_100 = data.get("caffeine_per_100")
        caffeine_per_std = data.get("caffeine_per_standard_unit")

        if unit == "piece":
            if caffeine_per_std is not None:
                caffeine_per_std = max(0.0, float(caffeine_per_std))
                caffeine_per_100 = round(caffeine_per_std / standard_size, 4)
            elif caffeine_per_100 is not None:
                caffeine_per_100 = max(0.0, float(caffeine_per_100))
                caffeine_per_std = round(caffeine_per_100 * standard_size, 2)
            else:
                caffeine_per_100 = 0.0
                caffeine_per_std = 0.0
        else:
            if caffeine_per_std is not None and caffeine_per_100 is None:
                caffeine_per_std = max(0.0, float(caffeine_per_std))
                caffeine_per_100 = round((caffeine_per_std / standard_size) * 100.0, 2)
            elif caffeine_per_100 is not None and caffeine_per_std is None:
                caffeine_per_100 = max(0.0, float(caffeine_per_100))
                caffeine_per_std = round((caffeine_per_100 * standard_size) / 100.0, 2)
            elif caffeine_per_100 is not None and caffeine_per_std is not None:
                caffeine_per_100 = max(0.0, float(caffeine_per_100))
                caffeine_per_std = max(0.0, float(caffeine_per_std))
            else:
                caffeine_per_100 = 0.0
                caffeine_per_std = 0.0

        now = _now_iso()
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM products WHERE normalized_name = ?", (norm,)
            ).fetchone()
            if existing is not None:
                conn.execute(
                    """
                    UPDATE products SET
                        name = ?,
                        category = ?,
                        unit = ?,
                        standard_size = ?,
                        caffeine_per_100 = ?,
                        caffeine_per_standard_unit = ?,
                        source = ?,
                        notes = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        name,
                        str(data.get("category", "Getränk")),
                        unit,
                        standard_size,
                        caffeine_per_100,
                        caffeine_per_std,
                        str(data.get("source", "manual")),
                        str(data.get("notes", "")),
                        now,
                        existing["id"],
                    ),
                )
                product_id = int(existing["id"])
            else:
                cur = conn.execute(
                    """
                    INSERT INTO products (
                        name, normalized_name, category, unit, standard_size,
                        caffeine_per_100, caffeine_per_standard_unit,
                        source, notes, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        norm,
                        str(data.get("category", "Getränk")),
                        unit,
                        standard_size,
                        caffeine_per_100,
                        caffeine_per_std,
                        str(data.get("source", "manual")),
                        str(data.get("notes", "")),
                        now,
                    ),
                )
                product_id = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        assert row is not None
        return dict(row)

    # ------------------------------------------------------------------
    # Intakes
    # ------------------------------------------------------------------
    def list_intakes(
        self, profile_id: int, since_iso: str | None = None
    ) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if since_iso:
                rows = conn.execute(
                    """
                    SELECT * FROM intakes
                    WHERE profile_id = ? AND start_time_iso >= ?
                    ORDER BY start_time_iso ASC, id ASC
                    """,
                    (profile_id, since_iso),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM intakes
                    WHERE profile_id = ?
                    ORDER BY start_time_iso ASC, id ASC
                    """,
                    (profile_id,),
                ).fetchall()
        return [dict(row) for row in rows]

    def add_intake(self, profile_id: int, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO intakes (
                    profile_id, product_id, product_name, unit, standard_size,
                    consumed_amount, consumed_percent, caffeine_mg,
                    start_time_iso, duration_minutes, notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    data.get("product_id"),
                    str(data["product_name"]),
                    str(data.get("unit", "ml")),
                    float(data["standard_size"]),
                    float(data["consumed_amount"]),
                    float(data["consumed_percent"]),
                    float(data["caffeine_mg"]),
                    str(data["start_time_iso"]),
                    float(data.get("duration_minutes", 0.0)),
                    str(data.get("notes", "")),
                    _now_iso(),
                ),
            )
            row = conn.execute(
                "SELECT * FROM intakes WHERE id = ?", (int(cur.lastrowid),)
            ).fetchone()
        assert row is not None
        return dict(row)

    def update_intake(
        self, profile_id: int, intake_id: int, data: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM intakes WHERE id = ? AND profile_id = ?",
                (intake_id, profile_id),
            ).fetchone()
            if existing is None:
                return None

            conn.execute(
                """
                UPDATE intakes SET
                    product_id = ?,
                    product_name = ?,
                    unit = ?,
                    standard_size = ?,
                    consumed_amount = ?,
                    consumed_percent = ?,
                    caffeine_mg = ?,
                    start_time_iso = ?,
                    duration_minutes = ?,
                    notes = ?
                WHERE id = ? AND profile_id = ?
                """,
                (
                    data.get("product_id"),
                    str(data["product_name"]),
                    str(data.get("unit", "ml")),
                    float(data["standard_size"]),
                    float(data["consumed_amount"]),
                    float(data["consumed_percent"]),
                    float(data["caffeine_mg"]),
                    str(data["start_time_iso"]),
                    float(data.get("duration_minutes", 0.0)),
                    str(data.get("notes", "")),
                    intake_id,
                    profile_id,
                ),
            )
            row = conn.execute(
                "SELECT * FROM intakes WHERE id = ? AND profile_id = ?",
                (intake_id, profile_id),
            ).fetchone()
        assert row is not None
        return dict(row)

    def delete_intake(self, profile_id: int, intake_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM intakes WHERE id = ? AND profile_id = ?",
                (intake_id, profile_id),
            )
            return cur.rowcount > 0


class GuestSessionStore:
    """Transiente In-Memory-Verwaltung für den Gastmodus ohne Speicherzwang."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._profile: dict[str, Any] = self._make_default_guest_profile()
        self._intakes: list[dict[str, Any]] = []
        self._next_id = 1

    @staticmethod
    def _make_default_guest_profile() -> dict[str, Any]:
        profile = dict(DEFAULT_PROFILE_VALUES)
        profile["id"] = GUEST_PROFILE_ID
        profile["name"] = "Gastmodus (Temporär)"
        profile["created_at"] = _now_iso()
        return profile

    def get_profile(self) -> dict[str, Any]:
        with self._lock:
            return enrich_profile(deepcopy(self._profile))

    def update_profile(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            for key, value in data.items():
                if key in DEFAULT_PROFILE_VALUES and value is not None:
                    self._profile[key] = value
                elif key == "custom_half_life_h":
                    self._profile[key] = (
                        None if value in (None, "", 0) else float(value)
                    )
            return enrich_profile(deepcopy(self._profile))

    def list_intakes(self) -> list[dict[str, Any]]:
        with self._lock:
            items = [deepcopy(item) for item in self._intakes]
        items.sort(key=lambda x: (x["start_time_iso"], x["id"]))
        return items

    def add_intake(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            entry = {
                "id": self._next_id,
                "profile_id": GUEST_PROFILE_ID,
                "product_id": data.get("product_id"),
                "product_name": str(data["product_name"]),
                "unit": str(data.get("unit", "ml")),
                "standard_size": float(data["standard_size"]),
                "consumed_amount": float(data["consumed_amount"]),
                "consumed_percent": float(data["consumed_percent"]),
                "caffeine_mg": float(data["caffeine_mg"]),
                "start_time_iso": str(data["start_time_iso"]),
                "duration_minutes": float(data.get("duration_minutes", 0.0)),
                "notes": str(data.get("notes", "")),
                "created_at": _now_iso(),
            }
            self._next_id += 1
            self._intakes.append(entry)
            return deepcopy(entry)

    def update_intake(
        self, intake_id: int, data: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock:
            for idx, item in enumerate(self._intakes):
                if item["id"] == intake_id:
                    updated = {
                        **item,
                        "product_id": data.get("product_id"),
                        "product_name": str(data["product_name"]),
                        "unit": str(data.get("unit", "ml")),
                        "standard_size": float(data["standard_size"]),
                        "consumed_amount": float(data["consumed_amount"]),
                        "consumed_percent": float(data["consumed_percent"]),
                        "caffeine_mg": float(data["caffeine_mg"]),
                        "start_time_iso": str(data["start_time_iso"]),
                        "duration_minutes": float(data.get("duration_minutes", 0.0)),
                        "notes": str(data.get("notes", "")),
                    }
                    self._intakes[idx] = updated
                    return deepcopy(updated)
            return None

    def delete_intake(self, intake_id: int) -> bool:
        with self._lock:
            before = len(self._intakes)
            self._intakes = [item for item in self._intakes if item["id"] != intake_id]
            return len(self._intakes) < before

    def reset(self) -> dict[str, Any]:
        with self._lock:
            self._profile = self._make_default_guest_profile()
            self._intakes = []
            self._next_id = 1
            return enrich_profile(deepcopy(self._profile))

    def save_to_database(
        self, db: DatabaseManager, profile_name: str | None = None
    ) -> dict[str, Any]:
        """Übernimmt das aktuelle Gastprofil inkl. Einnahmen dauerhaft nach SQLite."""
        with self._lock:
            profile_data = deepcopy(self._profile)
            intakes = deepcopy(self._intakes)

        if profile_name and profile_name.strip():
            profile_data["name"] = profile_name.strip()
        elif profile_data["name"].startswith("Gastmodus"):
            profile_data["name"] = "Gespeichertes Gastprofil"

        created = db.create_profile(profile_data)
        for intake in intakes:
            db.add_intake(created["id"], intake)
        return created
