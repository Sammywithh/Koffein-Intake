"""Tests für Produkt-Cache, Auto-Recherche und manuelle Korrektur."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from koffein_intake.database import DatabaseManager
from koffein_intake.product_lookup import ProductLookupService


def test_seed_cache_products_present(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "prod.db", seed_default_profile=False)
    service = ProductLookupService(db=db)

    monster = service.research_product("Monster Energy", allow_online=False)
    assert monster["cache_hit"] is True
    assert monster["standard_size"] == 500.0
    assert monster["caffeine_per_standard_unit"] == 160.0
    assert monster["caffeine_per_100"] == 32.0

    creamer = service.research_product("Kaffeeweißer", allow_online=False)
    assert creamer["cache_hit"] is True
    assert creamer["caffeine_per_standard_unit"] == 0.0

    tablet = service.research_product("Koffeintablette", allow_online=False)
    assert tablet["cache_hit"] is True
    assert tablet["unit"] == "piece"
    assert tablet["caffeine_per_standard_unit"] == 200.0


def test_heuristic_research_and_caching(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "heur.db", seed_default_profile=False)
    service = ProductLookupService(db=db)

    energy = service.research_product("Effect Energy 330ml", allow_online=False)
    assert energy["cache_hit"] is False
    assert energy["source"] == "heuristic"
    assert energy["unit"] == "ml"
    assert energy["standard_size"] == 330.0
    assert energy["caffeine_per_100"] == 32.0
    assert abs(energy["caffeine_per_standard_unit"] - 105.6) < 0.05

    # Zweite Abfrage muss direkt aus dem SQLite-Cache bedient werden
    cached = service.research_product("Effect Energy 330ml", allow_online=False)
    assert cached["cache_hit"] is True

    # Entkoffeinierter / koffeinfreier Begriff -> 0 mg
    herbal = service.research_product("Bio Kamillentee 300ml", allow_online=False)
    assert herbal["caffeine_per_standard_unit"] == 0.0

    # Manuelle Korrektur überschreibt Cache
    updated = db.upsert_product(
        {
            "name": "Effect Energy 330ml",
            "category": "Energy Drink",
            "unit": "ml",
            "standard_size": 330.0,
            "caffeine_per_100": 35.0,
            "source": "manual",
        }
    )
    assert abs(updated["caffeine_per_standard_unit"] - 115.5) < 0.05


def test_openfoodfacts_api_lookup_with_mock_transport(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "openfoodfacts.org" in str(request.url):
            body = {
                "products": [
                    {
                        "product_name": "Holy Energy Peach 500ml",
                        "quantity": "500 ml",
                        "nutriments": {
                            "caffeine_100g": 0.032,
                            "caffeine_unit": "g",
                        },
                    }
                ]
            }
            return httpx.Response(200, text=json.dumps(body))
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        db = DatabaseManager(tmp_path / "off.db", seed_default_profile=False)
        service = ProductLookupService(db=db, http_client=client)
        result = service.research_product("Holy Energy Peach", allow_online=True)

    assert result["source"] == "openfoodfacts"
    assert result["standard_size"] == 500.0
    assert result["caffeine_per_100"] == 32.0
    assert result["caffeine_per_standard_unit"] == 160.0


def test_booster_energy_classified_as_energy_drink(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "booster.db", seed_default_profile=False)
    service = ProductLookupService(db=db)

    # Seed-Treffer für "Booster Energy" und "Booster Energy Drink"
    booster_seed = service.research_product("Booster Energy", allow_online=False)
    assert booster_seed["category"] == "Energy Drink"
    assert booster_seed["unit"] == "ml"
    assert booster_seed["standard_size"] == 330.0
    assert booster_seed["caffeine_per_100"] == 32.0
    assert abs(booster_seed["caffeine_per_standard_unit"] - 105.6) < 0.05

    booster_500_seed = service.research_product("Booster Energy Drink", allow_online=False)
    assert booster_500_seed["category"] == "Energy Drink"
    assert booster_500_seed["unit"] == "ml"
    assert booster_500_seed["standard_size"] == 500.0
    assert booster_500_seed["caffeine_per_100"] == 32.0
    assert booster_500_seed["caffeine_per_standard_unit"] == 160.0

    # Heuristik für explizite Mengen/Varianten ohne exakten Seed
    booster_330 = service.research_product("Booster Energy 330ml", allow_online=False)
    assert booster_330["category"] == "Energy Drink"
    assert booster_330["unit"] == "ml"
    assert booster_330["standard_size"] == 330.0
    assert booster_330["caffeine_per_100"] == 32.0

    booster_500 = service.research_product("Booster 500ml", allow_online=False)
    assert booster_500["category"] == "Energy Drink"
    assert booster_500["unit"] == "ml"
    assert booster_500["standard_size"] == 500.0
    assert booster_500["caffeine_per_100"] == 32.0

    # Explizites Pre-Workout-Pulver bleibt g-basiertes Supplement
    preworkout = service.research_product("Pre-Workout Booster Pulver", allow_online=False)
    assert preworkout["category"] == "Supplement"
    assert preworkout["unit"] == "g"
    assert preworkout["standard_size"] == 15.0

    # Cache-Poisoning-Schutz via force_refresh=True (überschreibt alten fehlerhaften Heuristik-Eintrag)
    db.upsert_product(
        {
            "name": "Booster Special",
            "category": "Supplement",
            "unit": "g",
            "standard_size": 15.0,
            "caffeine_per_100": 1333.33,
            "caffeine_per_standard_unit": 200.0,
            "source": "heuristic",
        }
    )
    refreshed = service.research_product("Booster Special", allow_online=False, force_refresh=True)
    assert refreshed["cache_hit"] is False
    assert refreshed["category"] == "Energy Drink"
    assert refreshed["unit"] == "ml"
    assert refreshed["caffeine_per_100"] == 32.0

    # OpenFoodFacts-Fallback über ingredients_text_de (Regex) sowie categories_tags ('en:energy-drinks')
    def off_handler(request: httpx.Request) -> httpx.Response:
        assert "de.openfoodfacts.org" in str(request.url)
        assert "page_size=20" in str(request.url)
        query_str = str(request.url)
        if "Ingredients" in query_str:
            body = {
                "products": [
                    {
                        "product_name": "Booster Ingredients Edition 330ml",
                        "quantity": "330 ml",
                        "ingredients_text_de": "Wasser, Zucker, Taurin, Koffein (32 mg/100 ml).",
                        "nutriments": {},
                    }
                ]
            }
        else:
            body = {
                "products": [
                    {
                        "product_name": "Booster Tag Edition 500ml",
                        "quantity": "500 ml",
                        "categories_tags": ["en:beverages", "en:energy-drinks"],
                        "nutriments": {},
                    }
                ]
            }
        return httpx.Response(200, text=json.dumps(body))

    with httpx.Client(transport=httpx.MockTransport(off_handler)) as client:
        off_db = DatabaseManager(tmp_path / "off_fallback.db", seed_default_profile=False)
        off_service = ProductLookupService(db=off_db, http_client=client)

        ing_res = off_service.research_product("Booster Ingredients", allow_online=True)
        assert ing_res["source"] == "openfoodfacts"
        assert ing_res["unit"] == "ml"
        assert ing_res["standard_size"] == 330.0
        assert ing_res["caffeine_per_100"] == 32.0

        tag_res = off_service.research_product("Booster Tag", allow_online=True)
        assert tag_res["source"] == "openfoodfacts"
        assert tag_res["unit"] == "ml"
        assert tag_res["standard_size"] == 500.0
        assert tag_res["caffeine_per_100"] == 32.0

