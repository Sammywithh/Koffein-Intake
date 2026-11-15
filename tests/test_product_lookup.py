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
