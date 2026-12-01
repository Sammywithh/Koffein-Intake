"""End-to-End-Integrationstests für alle FastAPI-REST-Endpunkte."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from koffein_intake.api import create_app


@dataclass
class _ASGIResponse:
    status_code: int
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.content.decode("utf-8"))


class ASGITestClient:
    """Leichtgewichtiger synchroner In-Process-ASGI-Client ohne SocketPair-Portal."""

    def __init__(self, app: Any) -> None:
        self.app = app

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
    ) -> _ASGIResponse:
        query_bytes = urlencode(params or {}, doseq=True).encode("ascii")
        body_bytes = (
            json.dumps(json_data, ensure_ascii=False).encode("utf-8")
            if json_data is not None
            else b""
        )

        headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
        if json_data is not None:
            headers.append((b"content-type", b"application/json"))
            headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))

        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": query_bytes,
            "root_path": "",
            "headers": headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        sent_request = False
        status_code = 500
        resp_headers: dict[str, str] = {}
        chunks: list[bytes] = []

        async def receive() -> dict[str, Any]:
            nonlocal sent_request
            if not sent_request:
                sent_request = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message: dict[str, Any]) -> None:
            nonlocal status_code, resp_headers
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                resp_headers = {
                    k.decode("latin-1").lower(): v.decode("latin-1")
                    for k, v in message.get("headers", [])
                }
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        coro = self.app(scope, receive, send)
        try:
            while True:
                coro.send(None)
        except StopIteration:
            pass
        return _ASGIResponse(
            status_code=status_code,
            headers=resp_headers,
            content=b"".join(chunks),
        )

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> _ASGIResponse:
        return self.request("GET", path, params=params)

    def post(
        self,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> _ASGIResponse:
        return self.request("POST", path, params=params, json_data=json)

    def put(
        self,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> _ASGIResponse:
        return self.request("PUT", path, params=params, json_data=json)

    def delete(self, path: str, *, params: dict[str, Any] | None = None) -> _ASGIResponse:
        return self.request("DELETE", path, params=params)


def test_full_api_workflow(tmp_path: Path) -> None:
    app = create_app(custom_dir=tmp_path / "appdata")
    client = ASGITestClient(app)

    # 1. UI & Status
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "Koffein-Intake" in root_resp.text

    status_resp = client.get("/api/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["storage_mode"] == "custom"
    assert Path(status_data["db_path"]).exists()

    # 2. Profile & Gastmodus
    prof_resp = client.get("/api/profiles").json()
    assert len(prof_resp["profiles"]) >= 1
    assert prof_resp["guest"]["id"] == -1

    new_prof = client.post(
        "/api/profiles",
        json={
            "name": "Kathi",
            "gender": "w",
            "weight_kg": 62.0,
            "height_cm": 168.0,
            "age": 27,
            "base_half_life_h": 4.5,
            "is_smoker": False,
            "oral_contraceptives": True,
            "habituation": "low",
            "sleep_time": "22:30",
            "sleep_threshold_mg": 40.0,
        },
    ).json()
    pid = new_prof["id"]
    assert new_prof["effective_half_life_h"] > 6.0

    # Gastmodus updaten & zurücksetzen
    guest_upd = client.put("/api/profiles/-1", json={"weight_kg": 85.0}).json()
    assert guest_upd["weight_kg"] == 85.0
    guest_rst = client.post("/api/guest/reset").json()
    assert guest_rst["guest"]["weight_kg"] == 75.0

    # 3. Produkt-Recherche & manuelle Korrektur
    res_monster = client.post(
        "/api/products/research",
        json={"query": "Monster Energy", "allow_online": False},
    ).json()
    assert res_monster["caffeine_per_standard_unit"] == 160.0

    res_creamer = client.post(
        "/api/products/research",
        json={"query": "Kaffeeweißer", "allow_online": False},
    ).json()
    assert res_creamer["caffeine_per_standard_unit"] == 0.0

    manual_prod = client.post(
        "/api/products",
        json={
            "name": "Mein Spezialkaffee",
            "category": "Kaffee",
            "unit": "ml",
            "standard_size": 300.0,
            "caffeine_per_100": 45.0,
        },
    ).json()
    assert manual_prod["caffeine_per_standard_unit"] == 135.0

    # 4. Einnahme erfassen (50% einer 500ml Monster Energy Dose über 30 Min)
    intake_resp = client.post(
        "/api/intakes",
        json={
            "profile_id": pid,
            "product_id": res_monster["id"],
            "product_name": res_monster["name"],
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 250.0,
            "consumed_percent": 50.0,
            "caffeine_mg": 80.0,
            "start_time_iso": "2026-11-14T09:00:00",
            "duration_minutes": 30.0,
        },
    )
    assert intake_resp.status_code == 200
    intake_id = intake_resp.json()["id"]

    # 5. PK-Kurve & Optimierung abrufen
    curve = client.get(
        "/api/pharmacokinetics/curve",
        params={"profile_id": pid, "reference_time_iso": "2026-11-14T11:00:00"},
    ).json()
    assert len(curve["timestamps"]) > 50
    assert curve["summary"]["daily_peak_mg"] > 60.0
    assert curve["summary"]["daily_peak_plasma_mg_l"] > 1.0

    opt = client.post(
        "/api/pharmacokinetics/optimize",
        json={
            "profile_id": pid,
            "candidate_dose_mg": 63.0,
            "candidate_duration_minutes": 5.0,
            "reference_time_iso": "2026-11-14T11:00:00",
            "bedtime_iso": "2026-11-14T22:30:00",
            "sleep_target_mg": 40.0,
        },
    ).json()
    assert "peak_optimization" in opt
    assert "sleep_optimization" in opt
    assert opt["preview_curve"]["has_preview"] is True

    # 6. Aufräumen
    del_intake = client.delete(f"/api/intakes/{intake_id}", params={"profile_id": pid})
    assert del_intake.status_code == 200


def test_ui_serves_help_toggletips_and_modern_styles(tmp_path: Path) -> None:
    app = create_app(custom_dir=tmp_path / "ui_test")
    client = ASGITestClient(app)

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    html = root_resp.text
    assert '<meta name="text-scale" content="scale">' in html
    assert 'popover="hint"' in html
    assert 'interestfor="help-prof-ka"' in html
    assert 'popovertarget="help-prof-ka"' in html
    assert 'id="guest-save-dialog"' in html
    assert 'id="daily-dose-progress"' in html
    assert 'id="prof-max-daily-dose"' in html
    assert 'interestfor="help-kpi-daily-max"' in html

    static_dir = Path(app.state.paths.data_dir)
    assert static_dir.exists()
    css_text = (Path(__file__).resolve().parents[1] / "src" / "koffein_intake" / "static" / "styles.css").read_text(encoding="utf-8")
    js_text = (Path(__file__).resolve().parents[1] / "src" / "koffein_intake" / "static" / "app.js").read_text(encoding="utf-8")
    assert "light-dark(" in css_text
    assert "position-area: block-start" in css_text
    assert "initHelpPopovers" in js_text


def test_active_profile_persistence_and_daily_dose_across_restarts(tmp_path: Path) -> None:
    app_dir = tmp_path / "persistent_appdata"
    app1 = create_app(custom_dir=app_dir)
    client1 = ASGITestClient(app1)

    created = client1.post(
        "/api/profiles",
        json={
            "name": "Semih",
            "gender": "m",
            "weight_kg": 78.0,
            "height_cm": 180.0,
            "age": 28,
            "max_daily_dose_mg": 300.0,
        },
    ).json()
    pid = created["id"]
    assert created["max_daily_dose_mg"] == 300.0

    # Profilwechsel explizit speichern
    act_resp = client1.put("/api/profiles/active", json={"profile_id": pid})
    assert act_resp.status_code == 200
    assert act_resp.json()["default_profile_id"] == pid

    # Zwei Einnahmen am selben Tag (320 mg > 300 mg Limit)
    for hh in ("09:00", "13:00"):
        client1.post(
            "/api/intakes",
            json={
                "profile_id": pid,
                "product_name": "Monster Energy",
                "unit": "ml",
                "standard_size": 500.0,
                "consumed_amount": 500.0,
                "consumed_percent": 100.0,
                "caffeine_mg": 160.0,
                "start_time_iso": f"2026-11-17T{hh}:00",
                "duration_minutes": 15.0,
            },
        )

    # Neustart der App mit demselben Datenverzeichnis
    app2 = create_app(custom_dir=app_dir)
    client2 = ASGITestClient(app2)
    prof_state = client2.get("/api/profiles").json()
    assert prof_state["active_profile_id"] == pid
    matched = [p for p in prof_state["profiles"] if p["id"] == pid][0]
    assert matched["name"] == "Semih"
    assert matched["max_daily_dose_mg"] == 300.0

    curve = client2.get(
        "/api/pharmacokinetics/curve",
        params={"profile_id": pid, "reference_time_iso": "2026-11-17T14:00:00"},
    ).json()
    assert curve["summary"]["daily_total_dose_mg"] == 320.0
    assert curve["summary"]["max_daily_dose_mg"] == 300.0
    assert curve["summary"]["daily_dose_exceeded"] is True


def test_healthz_cache_headers_and_server_cli_env(tmp_path: Path, monkeypatch) -> None:
    from koffein_intake.main import build_parser

    app = create_app(custom_dir=tmp_path / "srv_test")
    client = ASGITestClient(app)

    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["database"] == "ok"

    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert index_resp.headers.get("cache-control") == "no-cache"

    # CLI ENV-Defaults für systemd/Linux-Serverdienst prüfen
    monkeypatch.setenv("KOFFEIN_HOST", "0.0.0.0")
    monkeypatch.setenv("KOFFEIN_PORT", "9090")
    monkeypatch.setenv("KOFFEIN_DATA_DIR", "/var/lib/koffein-intake")
    monkeypatch.setenv("KOFFEIN_NO_BROWSER", "1")
    monkeypatch.setenv("KOFFEIN_PROXY_HEADERS", "true")
    monkeypatch.setenv("KOFFEIN_LOG_LEVEL", "warning")

    args = build_parser().parse_args([])
    assert args.host == "0.0.0.0"
    assert args.port == 9090
    assert args.data_dir == "/var/lib/koffein-intake"
    assert args.no_browser is True
    assert args.proxy_headers is True
    assert args.log_level == "warning"


def test_intake_edit_endpoint_logo_and_history_ui(tmp_path: Path) -> None:
    app = create_app(custom_dir=tmp_path / "edit_logo_test")
    client = ASGITestClient(app)

    # 1. Favicon & Logo-SVG + neue UI-Elemente in index.html
    fav_resp = client.get("/favicon.ico")
    assert fav_resp.status_code == 200
    assert "<svg" in fav_resp.text

    logo_path = Path(__file__).resolve().parents[1] / "src" / "koffein_intake" / "static" / "logo.svg"
    assert logo_path.exists()
    assert "<svg" in logo_path.read_text(encoding="utf-8")

    html = client.get("/").text
    assert "/static/logo.svg" in html
    assert 'id="tab-btn-today"' in html
    assert 'id="tab-btn-history"' in html
    assert 'id="delete-intake-dialog"' in html
    assert 'id="edit-intake-dialog"' in html

    # 2. Einnahme anlegen (0 Min. Bolus) und anschließend über PUT auf 60 Min. ändern
    pid = client.get("/api/profiles").json()["profiles"][0]["id"]
    created = client.post(
        "/api/intakes",
        json={
            "profile_id": pid,
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 500.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 160.0,
            "start_time_iso": "2026-11-20T09:00:00",
            "duration_minutes": 0.0,
        },
    ).json()

    curve_before = client.get(
        "/api/pharmacokinetics/curve",
        params={"profile_id": pid, "reference_time_iso": "2026-11-20T10:00:00"},
    ).json()

    upd_resp = client.put(
        f"/api/intakes/{created['id']}",
        json={
            "profile_id": pid,
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 500.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 160.0,
            "start_time_iso": "2026-11-20T09:00:00",
            "duration_minutes": 60.0,
        },
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["duration_minutes"] == 60.0

    curve_after = client.get(
        "/api/pharmacokinetics/curve",
        params={"profile_id": pid, "reference_time_iso": "2026-11-20T10:00:00"},
    ).json()
    assert curve_after["summary"]["daily_peak_mg"] < curve_before["summary"]["daily_peak_mg"]

    # 3. Fehlerfälle: ungültiges Zeitformat (400) & unbekannte ID (404)
    bad_time = client.put(
        f"/api/intakes/{created['id']}",
        json={
            "profile_id": pid,
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 500.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 160.0,
            "start_time_iso": "not-a-timestamp",
            "duration_minutes": 30.0,
        },
    )
    assert bad_time.status_code == 400

    missing = client.put(
        "/api/intakes/99999",
        json={
            "profile_id": pid,
            "product_name": "Monster Energy",
            "unit": "ml",
            "standard_size": 500.0,
            "consumed_amount": 500.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 160.0,
            "start_time_iso": "2026-11-20T09:00:00",
            "duration_minutes": 30.0,
        },
    )
    assert missing.status_code == 404

    # 4. Gastmodus PUT /api/intakes/{id}
    guest_item = client.post(
        "/api/intakes",
        json={
            "profile_id": -1,
            "product_name": "Filterkaffee",
            "unit": "ml",
            "standard_size": 250.0,
            "consumed_amount": 250.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 100.0,
            "start_time_iso": "2026-11-20T08:00:00",
            "duration_minutes": 10.0,
        },
    ).json()
    guest_upd = client.put(
        f"/api/intakes/{guest_item['id']}",
        json={
            "profile_id": -1,
            "product_name": "Filterkaffee",
            "unit": "ml",
            "standard_size": 250.0,
            "consumed_amount": 250.0,
            "consumed_percent": 100.0,
            "caffeine_mg": 100.0,
            "start_time_iso": "2026-11-20T08:00:00",
            "duration_minutes": 30.0,
        },
    )
    assert guest_upd.status_code == 200
    assert guest_upd.json()["duration_minutes"] == 30.0


def test_runtime_validation_and_mobile_assets(tmp_path: Path) -> None:
    import re

    app = create_app(custom_dir=tmp_path / "runtime_mobile_test")
    client = ASGITestClient(app)
    pid = client.get("/api/profiles").json()["profiles"][0]["id"]

    # 1. Ungültige ISO-Zeitstempel liefern sauber 400 statt 500
    bad_curve = client.get(
        "/api/pharmacokinetics/curve",
        params={"profile_id": pid, "reference_time_iso": "kein-datum"},
    )
    assert bad_curve.status_code == 400

    bad_opt_ref = client.post(
        "/api/pharmacokinetics/optimize",
        json={
            "profile_id": pid,
            "candidate_dose_mg": 80.0,
            "reference_time_iso": "ungueltig",
        },
    )
    assert bad_opt_ref.status_code == 400

    bad_opt_bed = client.post(
        "/api/pharmacokinetics/optimize",
        json={
            "profile_id": pid,
            "candidate_dose_mg": 80.0,
            "bedtime_iso": "2026-99-99T99:99:00",
        },
    )
    assert bad_opt_bed.status_code == 400

    bad_since = client.get(
        "/api/intakes",
        params={"profile_id": pid, "since_iso": "not-an-iso"},
    )
    assert bad_since.status_code == 400

    # 2. Ungültige sleep_time-Formate liefern sauber 422
    for invalid_sleep in ("25:99", "invalid", "23:60", ""):
        r_create = client.post(
            "/api/profiles",
            json={"name": "Testprofil", "sleep_time": invalid_sleep},
        )
        assert r_create.status_code == 422

        r_update = client.put(
            f"/api/profiles/{pid}",
            json={"sleep_time": invalid_sleep},
        )
        assert r_update.status_code == 422

        r_opt_sleep = client.post(
            "/api/pharmacokinetics/optimize",
            json={
                "profile_id": pid,
                "candidate_dose_mg": 80.0,
                "sleep_time": invalid_sleep,
            },
        )
        assert r_opt_sleep.status_code == 422

    # 3. Reine Leerzeichen-Strings werden als ungültig abgewiesen (422)
    assert client.post("/api/profiles", json={"name": "   "}).status_code == 422
    assert (
        client.post(
            "/api/products",
            json={"name": "   ", "unit": "ml", "standard_size": 250.0, "caffeine_per_100": 32.0},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/products/research",
            json={"query": "   ", "allow_online": False},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/intakes",
            json={
                "profile_id": pid,
                "product_name": "   ",
                "unit": "ml",
                "standard_size": 250.0,
                "consumed_amount": 250.0,
                "consumed_percent": 100.0,
                "caffeine_mg": 80.0,
                "start_time_iso": "2026-11-20T09:00:00",
                "duration_minutes": 10.0,
            },
        ).status_code
        == 422
    )

    # 4. Mobile-/PWA-Assets & HTML-Integrität prüfen
    static_dir = Path(__file__).resolve().parents[1] / "src" / "koffein_intake" / "static"
    manifest_path = static_dir / "manifest.webmanifest"
    assert manifest_path.exists()
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest_data["short_name"] == "Koffein-Intake"
    assert manifest_data["display"] == "standalone"

    html = client.get("/").text
    assert "viewport-fit=cover" in html
    assert "/static/manifest.webmanifest" in html
    assert 'name="theme-color"' in html
    assert 'rel="apple-touch-icon"' in html
    assert 'id="btn-mobile-jump-intake"' in html
    assert 'id="intake-form-section"' in html

    # 5. Alle document.getElementById("...") Referenzen in app.js müssen in index.html existieren
    js_text = (static_dir / "app.js").read_text(encoding="utf-8")
    js_ids = set(re.findall(r'document\.getElementById\("([^"]+)"\)', js_text))
    html_ids = set(re.findall(r'\bid="([^"]+)"', html))
    missing_ids = js_ids - html_ids
    assert not missing_ids, f"Fehlende DOM-IDs in index.html: {sorted(missing_ids)}"




