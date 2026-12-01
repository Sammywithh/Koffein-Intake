"""Intelligente Produkterfassung, SQLite-Cache und mehrstufige Auto-Recherche."""

from __future__ import annotations

import json
import math
import os
import re
import threading
from typing import Any

import httpx

from koffein_intake import __version__
from koffein_intake.database import DatabaseManager, normalize_product_name

SEED_PRODUCTS: list[dict[str, Any]] = [
    {
        "name": "Monster Energy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "Standard 500 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Monster Energy Ultra",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 30.0,
        "caffeine_per_standard_unit": 150.0,
        "source": "seed",
        "notes": "Zuckerfreie 500 ml Dose",
    },
    {
        "name": "Red Bull",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 80.0,
        "source": "seed",
        "notes": "Klassische 250 ml Dose",
    },
    {
        "name": "Rockstar Energy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml Dose",
    },
    {
        "name": "Reign Total Body Fuel",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 40.0,
        "caffeine_per_standard_unit": 200.0,
        "source": "seed",
        "notes": "Hochdosierter Fitness-Energy-Drink (500 ml)",
    },
    {
        "name": "Booster Energy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 330.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 105.6,
        "source": "seed",
        "notes": "330 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Booster Energy Drink",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Effect Energy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "28 Black",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 80.0,
        "source": "seed",
        "notes": "250 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Kong Strong",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 80.0,
        "source": "seed",
        "notes": "250 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Flying Power",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Gönrgy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml Dose (32 mg/100 ml)",
    },
    {
        "name": "Holy Energy",
        "category": "Energy Drink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 32.0,
        "caffeine_per_standard_unit": 160.0,
        "source": "seed",
        "notes": "500 ml zubereitet (32 mg/100 ml)",
    },
    {
        "name": "Club-Mate",
        "category": "Mate",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 20.0,
        "caffeine_per_standard_unit": 100.0,
        "source": "seed",
        "notes": "0,5 l Flasche",
    },
    {
        "name": "Mio Mio Mate",
        "category": "Mate",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 20.0,
        "caffeine_per_standard_unit": 100.0,
        "source": "seed",
        "notes": "0,5 l Flasche",
    },
    {
        "name": "Mate Tee",
        "category": "Mate",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 25.0,
        "caffeine_per_standard_unit": 125.0,
        "source": "seed",
        "notes": "500 ml Zubereitung / Flasche (25 mg/100 ml)",
    },
    {
        "name": "Filterkaffee",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 40.0,
        "caffeine_per_standard_unit": 100.0,
        "source": "seed",
        "notes": "Große Tasse / Becher (250 ml)",
    },
    {
        "name": "Espresso",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 30.0,
        "caffeine_per_100": 210.0,
        "caffeine_per_standard_unit": 63.0,
        "source": "seed",
        "notes": "Einfacher Espresso (30 ml)",
    },
    {
        "name": "Doppelter Espresso",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 60.0,
        "caffeine_per_100": 210.0,
        "caffeine_per_standard_unit": 126.0,
        "source": "seed",
        "notes": "Doppio (60 ml)",
    },
    {
        "name": "Cappuccino",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 180.0,
        "caffeine_per_100": 35.0,
        "caffeine_per_standard_unit": 63.0,
        "source": "seed",
        "notes": "1 Espresso + Milchschaum",
    },
    {
        "name": "Latte Macchiato",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 25.2,
        "caffeine_per_standard_unit": 63.0,
        "source": "seed",
        "notes": "1 Espresso + viel Milch",
    },
    {
        "name": "Cold Brew Kaffee",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 50.0,
        "caffeine_per_standard_unit": 125.0,
        "source": "seed",
        "notes": "Kaltgebrauter Kaffee (250 ml)",
    },
    {
        "name": "Koffeintablette",
        "category": "Supplement",
        "unit": "piece",
        "standard_size": 1.0,
        "caffeine_per_100": 200.0,
        "caffeine_per_standard_unit": 200.0,
        "source": "seed",
        "notes": "1 Tablette = 200 mg Koffein",
    },
    {
        "name": "Koffeintablette 100mg",
        "category": "Supplement",
        "unit": "piece",
        "standard_size": 1.0,
        "caffeine_per_100": 100.0,
        "caffeine_per_standard_unit": 100.0,
        "source": "seed",
        "notes": "1 Tablette = 100 mg Koffein",
    },
    {
        "name": "Guarana Kapsel",
        "category": "Supplement",
        "unit": "piece",
        "standard_size": 1.0,
        "caffeine_per_100": 100.0,
        "caffeine_per_standard_unit": 100.0,
        "source": "seed",
        "notes": "1 Kapsel = ca. 100 mg Koffein",
    },
    {
        "name": "Pre-Workout Booster",
        "category": "Supplement",
        "unit": "g",
        "standard_size": 15.0,
        "caffeine_per_100": 1333.33,
        "caffeine_per_standard_unit": 200.0,
        "source": "seed",
        "notes": "1 Scoop (15 g Pulver)",
    },
    {
        "name": "Kaffeeweißer",
        "category": "Zusatz",
        "unit": "g",
        "standard_size": 10.0,
        "caffeine_per_100": 0.0,
        "caffeine_per_standard_unit": 0.0,
        "source": "seed",
        "notes": "Koffeinfreier Kaffeezusatz",
    },
    {
        "name": "Kondensmilch",
        "category": "Zusatz",
        "unit": "ml",
        "standard_size": 15.0,
        "caffeine_per_100": 0.0,
        "caffeine_per_standard_unit": 0.0,
        "source": "seed",
        "notes": "Koffeinfrei",
    },
    {
        "name": "Hafermilch",
        "category": "Zusatz",
        "unit": "ml",
        "standard_size": 200.0,
        "caffeine_per_100": 0.0,
        "caffeine_per_standard_unit": 0.0,
        "source": "seed",
        "notes": "Koffeinfrei",
    },
    {
        "name": "Wasser",
        "category": "Koffeinfrei",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 0.0,
        "caffeine_per_standard_unit": 0.0,
        "source": "seed",
        "notes": "Koffeinfrei",
    },
    {
        "name": "Entkoffeinierter Kaffee",
        "category": "Kaffee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 1.2,
        "caffeine_per_standard_unit": 3.0,
        "source": "seed",
        "notes": "Geringe Restmenge (~3 mg pro Tasse)",
    },
    {
        "name": "Coca-Cola",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 330.0,
        "caffeine_per_100": 10.0,
        "caffeine_per_standard_unit": 33.0,
        "source": "seed",
        "notes": "330 ml Dose",
    },
    {
        "name": "Cola Zero",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 330.0,
        "caffeine_per_100": 10.0,
        "caffeine_per_standard_unit": 33.0,
        "source": "seed",
        "notes": "330 ml Dose",
    },
    {
        "name": "Fritz-Kola",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 330.0,
        "caffeine_per_100": 25.0,
        "caffeine_per_standard_unit": 82.5,
        "source": "seed",
        "notes": "Erhöhter Koffeingehalt (25 mg/100 ml)",
    },
    {
        "name": "Paulaner Spezi",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 7.0,
        "caffeine_per_standard_unit": 35.0,
        "source": "seed",
        "notes": "0,5 l Flasche/Dose",
    },
    {
        "name": "Spezi",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 500.0,
        "caffeine_per_100": 25.0,
        "caffeine_per_standard_unit": 125.0,
        "source": "seed",
        "notes": "0,5 l Flasche/Dose (25 mg/100 ml)",
    },
    {
        "name": "Afri Cola",
        "category": "Softdrink",
        "unit": "ml",
        "standard_size": 330.0,
        "caffeine_per_100": 25.0,
        "caffeine_per_standard_unit": 82.5,
        "source": "seed",
        "notes": "Erhöhter Koffeingehalt (25 mg/100 ml)",
    },
    {
        "name": "Schwarzer Tee",
        "category": "Tee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 20.0,
        "caffeine_per_standard_unit": 50.0,
        "source": "seed",
        "notes": "250 ml Tasse (ca. 3 Min. Ziehzeit)",
    },
    {
        "name": "Grüner Tee",
        "category": "Tee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 12.0,
        "caffeine_per_standard_unit": 30.0,
        "source": "seed",
        "notes": "250 ml Tasse",
    },
    {
        "name": "Matcha Latte",
        "category": "Tee",
        "unit": "ml",
        "standard_size": 250.0,
        "caffeine_per_100": 28.0,
        "caffeine_per_standard_unit": 70.0,
        "source": "seed",
        "notes": "250 ml mit ca. 2 g Matcha",
    },
    {
        "name": "Zartbitterschokolade (70%)",
        "category": "Lebensmittel",
        "unit": "g",
        "standard_size": 100.0,
        "caffeine_per_100": 80.0,
        "caffeine_per_standard_unit": 80.0,
        "source": "seed",
        "notes": "100 g Tafel",
    },
]


def _extract_quantity_from_text(text: str) -> tuple[float | None, str | None]:
    """Extrahiert Mengenangaben wie '500 ml', '0,5 l', '330ml', '100 g' aus Freitext."""
    norm = text.lower().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)\s*(ml|l|g|kg|stück|stueck|stk|tabs?|tabletten?|kapseln?)\b", norm)
    if not match:
        return None, None
    val = float(match.group(1))
    if not math.isfinite(val) or val <= 0.0:
        return None, None
    unit_raw = match.group(2)
    if unit_raw == "l":
        return round(val * 1000.0, 2), "ml"
    if unit_raw == "ml":
        return round(val, 2), "ml"
    if unit_raw == "kg":
        return round(val * 1000.0, 2), "g"
    if unit_raw == "g":
        return round(val, 2), "g"
    return round(val, 2), "piece"


def _extract_explicit_mg_from_text(text: str) -> float | None:
    """Extrahiert explizite Koffeinangaben wie '200mg' oder '150 mg'."""
    norm = text.lower().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)\s*mg\b", norm)
    if match:
        return float(match.group(1))
    return None


def _heuristic_product_estimate(query: str) -> dict[str, Any]:
    """Regelbasierte Offline-Wissensheuristik für unbekannte Produkte."""
    clean_name = re.sub(r"\s+", " ", query.strip())
    lower = clean_name.lower()

    parsed_size, parsed_unit = _extract_quantity_from_text(clean_name)
    explicit_mg = _extract_explicit_mg_from_text(clean_name)

    def _finalize(
        category: str,
        default_unit: str,
        default_size: float,
        default_per_100: float,
        notes: str,
        default_per_piece: float | None = None,
    ) -> dict[str, Any]:
        unit = parsed_unit or default_unit
        size = parsed_size or default_size

        if unit == "piece":
            per_piece = explicit_mg if explicit_mg is not None else (default_per_piece or 200.0)
            per_std = round(per_piece * size, 2)
            per_100 = round(per_piece, 2)
        else:
            if explicit_mg is not None:
                per_std = round(explicit_mg, 2)
                per_100 = round((per_std / size) * 100.0, 2) if size > 0 else 0.0
            else:
                per_100 = round(default_per_100, 2)
                per_std = round((per_100 * size) / 100.0, 2)

        return {
            "name": clean_name,
            "category": category,
            "unit": unit,
            "standard_size": size,
            "caffeine_per_100": per_100,
            "caffeine_per_standard_unit": per_std,
            "source": "heuristic",
            "notes": notes,
        }

    # 1. Explizit koffeinfreie / Zusatz-Produkte zuerst prüfen
    caffeine_free_kw = (
        "kaffeeweißer",
        "kaffeeweisser",
        "creamer",
        "weißer",
        "weisser",
        "kondensmilch",
        "hafermilch",
        "sojamilch",
        "mandelmilch",
        "milch",
        "wasser",
        "water",
        "kamille",
        "pfefferminz",
        "kräutertee",
        "früchtetee",
        "rooibos",
        "entkoffeiniert",
        "decaf",
        "koffeinfrei",
        "caffeine free",
        "sprite",
        "fanta",
        "apfelschorle",
        "saft",
    )
    if any(kw in lower for kw in caffeine_free_kw):
        default_unit = "g" if any(w in lower for w in ("weißer", "weisser", "creamer", "pulver")) else "ml"
        default_size = 10.0 if default_unit == "g" else 250.0
        return _finalize(
            "Koffeinfrei / Zusatz",
            default_unit,
            default_size,
            0.0,
            "Automatisch als koffeinfrei eingestuft (manuell korrigierbar)",
        )

    # 2. Tabletten / Kapseln / Pillen
    if any(kw in lower for kw in ("tablette", "tablet", "kapsel", "capsule", "pille", "pill")):
        return _finalize(
            "Supplement",
            "piece",
            1.0,
            200.0,
            "Heuristische Schätzung für Koffeintablette/-kapsel",
            default_per_piece=200.0,
        )

    # 3. Pre-Workout / Booster Pulver (nur bei explizitem Pulver-/Pre-Workout-Bezug)
    powder_kw = ("pre-workout", "preworkout", "pulver", "powder", "scoop")
    if any(kw in lower for kw in powder_kw) or ("booster" in lower and parsed_unit == "g"):
        return _finalize(
            "Supplement",
            "g",
            15.0,
            1333.33,
            "Heuristische Schätzung für Pre-Workout-Pulver (~200 mg/Portion)",
        )

    # 4. Energy Shots
    if "shot" in lower and any(kw in lower for kw in ("energy", "koffein", "caffeine", "guarana")):
        return _finalize(
            "Energy Shot",
            "ml",
            60.0,
            333.33,
            "Heuristische Schätzung für Energy Shot (ca. 200 mg/60 ml)",
        )

    # 5. Energy Drinks
    if any(
        kw in lower
        for kw in (
            "energy",
            "drink",
            "dose",
            "can",
            "monster",
            "red bull",
            "rockstar",
            "reign",
            "effect",
            "bang",
            "celsius",
            "booster",
            "28 black",
            "kong strong",
            "flying power",
            "gönrgy",
            "goenrgy",
            "holy",
            "relentless",
        )
    ):
        if "red bull" in lower or "kong strong" in lower or "28 black" in lower:
            size = 250.0
        elif "booster" in lower and "500" not in lower:
            size = 330.0
        else:
            size = 500.0
        per_100 = 40.0 if "reign" in lower or "bang" in lower else 32.0
        return _finalize(
            "Energy Drink",
            "ml",
            size,
            per_100,
            "Heuristische Schätzung für Energy Drink (Standard 32 mg/100 ml)",
        )

    # 6. Mate
    if "mate" in lower:
        return _finalize(
            "Mate",
            "ml",
            500.0,
            20.0,
            "Heuristische Schätzung für Mate-Getränk (20 mg/100 ml)",
        )

    # 7. Espresso & Kaffee
    if "espresso" in lower or "ristretto" in lower:
        size = 60.0 if any(k in lower for k in ("doppelt", "double", "doppio")) else 30.0
        return _finalize(
            "Kaffee",
            "ml",
            size,
            210.0,
            "Heuristische Schätzung für Espresso",
        )

    if any(
        kw in lower
        for kw in (
            "kaffee",
            "coffee",
            "cappuccino",
            "latte",
            "americano",
            "flat white",
            "cold brew",
            "iced coffee",
            "macchiato",
            "mocha",
        )
    ):
        return _finalize(
            "Kaffee",
            "ml",
            250.0,
            40.0,
            "Heuristische Schätzung für Kaffeegetränk (~40 mg/100 ml)",
        )

    # 8. Cola / Spezi
    if any(kw in lower for kw in ("cola", "kola", "spezi", "mezzo", "pepsi", "dr pepper")):
        per_100 = 25.0 if ("fritz" in lower or "afri" in lower) else 10.0
        size = 500.0 if "spezi" in lower else 330.0
        return _finalize(
            "Softdrink",
            "ml",
            size,
            per_100,
            "Heuristische Schätzung für koffeinhaltiges Erfrischungsgetränk",
        )

    # 9. Tee / Matcha / Guarana
    if "matcha" in lower:
        return _finalize(
            "Tee",
            "ml",
            250.0,
            28.0,
            "Heuristische Schätzung für Matcha-Getränk",
        )

    if any(kw in lower for kw in ("schwarztee", "schwarzer tee", "black tea", "chai")):
        return _finalize(
            "Tee",
            "ml",
            250.0,
            20.0,
            "Heuristische Schätzung für Schwarztee",
        )

    if any(kw in lower for kw in ("grüntee", "grüner tee", "green tea", "oolong", "tee", "tea")):
        per_100 = 8.0 if ("eistee" in lower or "ice tea" in lower) else 12.0
        size = 500.0 if ("eistee" in lower or "ice tea" in lower) else 250.0
        return _finalize(
            "Tee",
            "ml",
            size,
            per_100,
            "Heuristische Schätzung für Teegetränk",
        )

    # 10. Schokolade / Kakao
    if any(kw in lower for kw in ("schokolade", "chocolate", "kakao", "cocoa")):
        per_100 = 80.0 if any(k in lower for k in ("zartbitter", "bitter", "dark", "70%", "85%")) else 25.0
        return _finalize(
            "Lebensmittel",
            "g",
            100.0,
            per_100,
            "Heuristische Schätzung für Kakao/Schokolade",
        )

    # 11. Unbekanntes Produkt -> sicherer Default mit Hinweis zur manuellen Korrektur
    return _finalize(
        "Benutzerdefiniert",
        "ml",
        250.0,
        0.0,
        "Unbekanntes Produkt: bitte Koffeingehalt und Standardgröße manuell prüfen",
    )


class ProductLookupService:
    """Mehrstufige Produktsuche: SQLite-Cache -> OpenFoodFacts -> LLM -> Heuristik."""

    def __init__(
        self,
        db: DatabaseManager,
        config: dict[str, Any] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.db = db
        self.config = config or {}
        self._external_http_client = http_client
        self._owned_http_client: httpx.Client | None = None
        self._http_lock = threading.Lock()
        self.db.seed_products_if_missing(SEED_PRODUCTS)

    def _get_http_client(self) -> httpx.Client:
        if self._external_http_client is not None:
            return self._external_http_client
        with self._http_lock:
            if self._owned_http_client is None or self._owned_http_client.is_closed:
                self._owned_http_client = httpx.Client(
                    timeout=httpx.Timeout(connect=2.0, read=4.0, write=4.0, pool=4.0),
                    limits=httpx.Limits(max_keepalive_connections=4, max_connections=8),
                    headers={
                        "User-Agent": (
                            f"Koffein-Intake/{__version__} "
                            "(+https://github.com/Sammywithh/Koffein-Intake)"
                        )
                    },
                )
            return self._owned_http_client

    def close(self) -> None:
        """Schließt den intern verwalteten HTTP-Connection-Pool sauber."""
        with self._http_lock:
            if self._owned_http_client is not None and not self._owned_http_client.is_closed:
                self._owned_http_client.close()
                self._owned_http_client = None

    def _find_best_cache_match(self, query: str) -> dict[str, Any] | None:
        exact = self.db.get_product_by_name(query)
        if exact is not None:
            return exact

        norm_q = normalize_product_name(query)
        q_tokens = set(re.findall(r"[a-z0-9äöüß]+", norm_q))
        if not q_tokens:
            return None

        candidates = self.db.list_products(query=query, limit=10)
        for cand in candidates:
            c_tokens = set(re.findall(r"[a-z0-9äöüß]+", cand["normalized_name"]))
            # Nur als direkter Treffer werten, wenn alle Such-Tokens abgedeckt sind
            if q_tokens.issubset(c_tokens) and len(c_tokens - q_tokens) <= 1:
                return cand
        return None

    @staticmethod
    def _extract_caffeine_per_100_from_off(prod: dict[str, Any]) -> float | None:
        """Extrahiert Koffein (mg/100 ml oder mg/100 g) aus OpenFoodFacts-Feldern."""
        nutriments = prod.get("nutriments") or {}
        caff_raw = nutriments.get("caffeine_100g")
        if caff_raw is not None:
            try:
                caff_val = float(caff_raw)
                if caff_val > 0:
                    caff_unit = str(nutriments.get("caffeine_unit") or "").strip().lower()
                    # OpenFoodFacts speichert teils in Gramm (< 1, z. B. 0.032) oder mg (z. B. 32)
                    if caff_unit == "g" or (caff_unit == "" and caff_val < 1.0):
                        return round(caff_val * 1000.0, 2)
                    return round(caff_val, 2)
            except (TypeError, ValueError):
                pass

        text_blob = " ".join(
            str(prod.get(k) or "")
            for k in (
                "product_name",
                "generic_name_de",
                "generic_name",
                "ingredients_text_de",
                "ingredients_text",
            )
        )
        m_mg = re.search(
            r"(\d+(?:[.,]\d+)?)\s*mg\s*(?:/|pro|je|per)\s*100\s*(?:ml|g)\b",
            text_blob,
            flags=re.IGNORECASE,
        )
        if m_mg:
            return round(float(m_mg.group(1).replace(",", ".")), 2)

        m_pct = re.search(
            r"(\d+(?:[.,]\d+)?)\s*%\s*(?:koffein|caffeine)\b|\b(?:koffein|caffeine)\b[^0-9%]{0,20}(\d+(?:[.,]\d+)?)\s*%",
            text_blob,
            flags=re.IGNORECASE,
        )
        if m_pct:
            raw_pct = m_pct.group(1) or m_pct.group(2)
            pct = float(raw_pct.replace(",", "."))
            if 0 < pct < 5.0:
                return round(pct * 1000.0, 2)

        categories_tags = prod.get("categories_tags") or []
        if any(str(tag).strip().lower() == "en:energy-drinks" for tag in categories_tags):
            return 32.0

        return None

    def _lookup_openfoodfacts(self, query: str) -> dict[str, Any] | None:
        url = "https://de.openfoodfacts.org/cgi/search.pl"
        params = {
            "search_terms": query,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page_size": 20,
        }
        try:
            client = self._get_http_client()
            resp = client.get(url, params=params, timeout=3.5)
            if resp.status_code != 200:
                return None
            payload = resp.json()
        except Exception:
            return None

        products = payload.get("products") or []
        q_tokens = set(re.findall(r"[a-z0-9äöüß]+", query.lower()))

        for prod in products:
            pname = str(prod.get("product_name") or "").strip()
            if not pname:
                continue
            p_tokens = set(re.findall(r"[a-z0-9äöüß]+", pname.lower()))
            if q_tokens and not (q_tokens & p_tokens):
                continue

            caff_mg_per_100 = self._extract_caffeine_per_100_from_off(prod)
            if caff_mg_per_100 is None:
                continue

            qty_str = str(prod.get("quantity") or prod.get("serving_size") or "")
            qty_val, qty_unit = _extract_quantity_from_text(qty_str)
            if qty_val is None:
                qty_val, qty_unit = _extract_quantity_from_text(pname)
            unit = qty_unit or "ml"
            standard_size = qty_val or 250.0
            caff_per_std = round((caff_mg_per_100 * standard_size) / 100.0, 2)

            return {
                "name": pname,
                "category": "OpenFoodFacts",
                "unit": unit,
                "standard_size": standard_size,
                "caffeine_per_100": caff_mg_per_100,
                "caffeine_per_standard_unit": caff_per_std,
                "source": "openfoodfacts",
                "notes": f"Abgerufen via OpenFoodFacts ({qty_str or 'Standardgröße geschätzt'})",
            }
        return None

    def _lookup_llm(self, query: str) -> dict[str, Any] | None:
        api_key = (
            str(self.config.get("llm_api_key") or "").strip()
            or os.environ.get("OPENAI_API_KEY", "").strip()
        )
        api_url = str(self.config.get("llm_api_url") or "").strip()
        if not api_key and not api_url:
            return None
        if not api_url:
            api_url = "https://api.openai.com/v1/chat/completions"

        model = str(self.config.get("llm_model") or "gpt-4o-mini").strip()
        prompt = (
            "Ermittle den typischen Koffeingehalt und die übliche Einzelpackungsgröße für "
            f"das Produkt '{query}'. Antworte ausschließlich mit einem JSON-Objekt mit den Feldern: "
            "name (str), category (str), unit ('ml'|'g'|'piece'), standard_size (float), "
            "caffeine_per_100 (float, mg pro 100ml/100g bzw. pro Stück), "
            "caffeine_per_standard_unit (float, mg pro Packung/Stück)."
        )
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        }
        try:
            client = self._get_http_client()
            resp = client.post(api_url, json=body, headers=headers, timeout=5.0)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            choices = payload.get("choices") or []
            if not choices or not isinstance(choices[0], dict):
                return None
            message = choices[0].get("message") or {}
            content = str(message.get("content") or "")
            match = re.search(r"\{.*\}", content, flags=re.DOTALL)
            if not match:
                return None
            data = json.loads(match.group(0))
            return {
                "name": str(data.get("name") or query).strip(),
                "category": str(data.get("category") or "LLM-Recherche"),
                "unit": data.get("unit") if data.get("unit") in ("ml", "g", "piece") else "ml",
                "standard_size": max(0.01, float(data.get("standard_size", 250.0))),
                "caffeine_per_100": max(0.0, float(data.get("caffeine_per_100", 0.0))),
                "caffeine_per_standard_unit": max(
                    0.0, float(data.get("caffeine_per_standard_unit", 0.0))
                ),
                "source": "llm",
                "notes": "Automatisch per LLM-Lookup ermittelt",
            }
        except Exception:
            return None

    def research_product(
        self,
        query: str,
        save_to_cache: bool = True,
        allow_online: bool | None = None,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Recherchiert ein Produkt über Cache -> OpenFoodFacts -> LLM -> Heuristik."""
        clean_query = re.sub(r"\s+", " ", query.strip())
        if not clean_query:
            raise ValueError("Produktname darf nicht leer sein.")

        cached = self._find_best_cache_match(clean_query)
        if cached is not None:
            if not force_refresh or cached.get("source") == "seed":
                return {**cached, "cache_hit": True}

        online_enabled = (
            bool(self.config.get("enable_online_lookup", True))
            if allow_online is None
            else bool(allow_online)
        )

        result: dict[str, Any] | None = None
        if online_enabled:
            result = self._lookup_openfoodfacts(clean_query)
            if result is None:
                result = self._lookup_llm(clean_query)

        if result is None:
            result = _heuristic_product_estimate(clean_query)

        if save_to_cache:
            # Sicherstellen, dass der gesuchte Name unter clean_query wiedergefunden wird
            if normalize_product_name(result["name"]) != normalize_product_name(clean_query):
                result["notes"] = (
                    f"{result.get('notes', '')} (Treffer für '{result['name']}')"
                ).strip()
                result["name"] = clean_query
            saved = self.db.upsert_product(result)
            return {**saved, "cache_hit": False}

        return {**result, "id": None, "cache_hit": False}
