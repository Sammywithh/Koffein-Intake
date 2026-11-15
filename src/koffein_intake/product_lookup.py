"""Intelligente Produkterfassung, SQLite-Cache und mehrstufige Auto-Recherche."""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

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

    # 3. Pre-Workout / Booster Pulver
    if any(kw in lower for kw in ("booster", "pre-workout", "preworkout", "pulver", "powder")):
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
            "monster",
            "red bull",
            "rockstar",
            "reign",
            "effect",
            "bang",
            "celsius",
            "booster",
            "kong strong",
            "flying power",
            "relentless",
        )
    ):
        size = 250.0 if ("red bull" in lower or "kong strong" in lower) else 500.0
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
        self._http_client = http_client
        self.db.seed_products_if_missing(SEED_PRODUCTS)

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

    def _lookup_openfoodfacts(self, query: str) -> dict[str, Any] | None:
        url = "https://world.openfoodfacts.org/cgi/search.pl"
        params = {
            "search_terms": query,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page_size": 5,
        }
        try:
            if self._http_client is not None:
                resp = self._http_client.get(url, params=params, timeout=3.0)
            else:
                with httpx.Client(timeout=3.0) as client:
                    resp = client.get(url, params=params)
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

            nutriments = prod.get("nutriments") or {}
            caff_raw = nutriments.get("caffeine_100g")
            if caff_raw is None:
                continue

            try:
                caff_val = float(caff_raw)
            except (TypeError, ValueError):
                continue

            caff_unit = str(nutriments.get("caffeine_unit") or "").strip().lower()
            # OpenFoodFacts speichert teils in Gramm (< 1, z. B. 0.032) oder mg (z. B. 32)
            if caff_unit == "g" or (caff_unit == "" and 0 < caff_val < 1.0):
                caff_mg_per_100 = round(caff_val * 1000.0, 2)
            else:
                caff_mg_per_100 = round(caff_val, 2)

            qty_str = str(prod.get("quantity") or prod.get("serving_size") or "")
            qty_val, qty_unit = _extract_quantity_from_text(qty_str)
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
            if self._http_client is not None:
                resp = self._http_client.post(api_url, json=body, headers=headers, timeout=5.0)
            else:
                with httpx.Client(timeout=5.0) as client:
                    resp = client.post(api_url, json=body, headers=headers)
            if resp.status_code != 200:
                return None
            content = resp.json()["choices"][0]["message"]["content"]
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
    ) -> dict[str, Any]:
        """Recherchiert ein Produkt über Cache -> OpenFoodFacts -> LLM -> Heuristik."""
        clean_query = re.sub(r"\s+", " ", query.strip())
        if not clean_query:
            raise ValueError("Produktname darf nicht leer sein.")

        cached = self._find_best_cache_match(clean_query)
        if cached is not None:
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
