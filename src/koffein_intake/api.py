"""FastAPI REST-Backend für Koffein-Intake."""

from __future__ import annotations

import asyncio
import platform
import re
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Callable, Literal, Optional, TypeVar

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T")


async def _run_maybe_in_executor(fn: Callable[[], T]) -> T:
    """Lagert blockierende Netzwerk-IO im Server-Event-Loop in einen Worker-Thread aus."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return fn()
    return await loop.run_in_executor(None, fn)

from koffein_intake import __version__
from koffein_intake.database import (
    GUEST_PROFILE_ID,
    DatabaseManager,
    GuestSessionStore,
)
from koffein_intake.paths import AppPaths, load_config, resolve_app_paths, save_config
from koffein_intake.pharmacokinetics import (
    generate_pk_series,
    optimize_drink_timing,
    parse_iso_local,
    resolve_next_bedtime,
)
from koffein_intake.product_lookup import ProductLookupService


SLEEP_TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


def _validate_sleep_time(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if not SLEEP_TIME_RE.match(value):
        raise ValueError("Ungültiges Uhrzeitformat (HH:MM erwartet).")
    return value


def _parse_iso_or_400(value: str, field_name: str = "Zeitstempel") -> datetime:
    try:
        return parse_iso_local(value)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Ungültiges Zeitformat für {field_name} (ISO-8601 erwartet).",
        ) from exc


class _StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class ProfilePayload(_StrictModel):
    name: str = Field(min_length=1, max_length=100)
    gender: Literal["m", "w", "d"] = "d"
    weight_kg: float = Field(default=75.0, ge=25.0, le=300.0, allow_inf_nan=False)
    height_cm: float = Field(default=175.0, ge=100.0, le=250.0, allow_inf_nan=False)
    age: int = Field(default=30, ge=10, le=120)
    base_half_life_h: float = Field(default=4.5, ge=1.0, le=16.0, allow_inf_nan=False)
    is_smoker: bool = False
    oral_contraceptives: bool = False
    habituation: Literal["low", "medium", "high"] = "low"
    custom_half_life_h: Optional[float] = Field(default=None, ge=1.0, le=16.0, allow_inf_nan=False)
    absorption_ka_per_h: float = Field(default=3.0, ge=0.2, le=15.0, allow_inf_nan=False)
    sleep_time: str = "23:00"
    sleep_threshold_mg: float = Field(default=40.0, ge=0.0, le=500.0, allow_inf_nan=False)
    max_daily_dose_mg: float = Field(default=400.0, ge=25.0, le=2000.0, allow_inf_nan=False)

    @field_validator("sleep_time")
    @classmethod
    def check_sleep_time(cls, value: str) -> str:
        validated = _validate_sleep_time(value)
        assert validated is not None
        return validated


class ProfileUpdatePayload(_StrictModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    gender: Optional[Literal["m", "w", "d"]] = None
    weight_kg: Optional[float] = Field(default=None, ge=25.0, le=300.0, allow_inf_nan=False)
    height_cm: Optional[float] = Field(default=None, ge=100.0, le=250.0, allow_inf_nan=False)
    age: Optional[int] = Field(default=None, ge=10, le=120)
    base_half_life_h: Optional[float] = Field(default=None, ge=1.0, le=16.0, allow_inf_nan=False)
    is_smoker: Optional[bool] = None
    oral_contraceptives: Optional[bool] = None
    habituation: Optional[Literal["low", "medium", "high"]] = None
    custom_half_life_h: Optional[float] = Field(default=None, ge=1.0, le=16.0, allow_inf_nan=False)
    clear_custom_half_life: bool = False
    absorption_ka_per_h: Optional[float] = Field(default=None, ge=0.2, le=15.0, allow_inf_nan=False)
    sleep_time: Optional[str] = None
    sleep_threshold_mg: Optional[float] = Field(default=None, ge=0.0, le=500.0, allow_inf_nan=False)
    max_daily_dose_mg: Optional[float] = Field(default=None, ge=25.0, le=2000.0, allow_inf_nan=False)

    @field_validator("sleep_time")
    @classmethod
    def check_sleep_time(cls, value: Optional[str]) -> Optional[str]:
        return _validate_sleep_time(value)


class ActiveProfilePayload(_StrictModel):
    profile_id: int


class GuestSavePayload(_StrictModel):
    profile_name: Optional[str] = None


class ProductResearchPayload(_StrictModel):
    query: str = Field(min_length=1, max_length=160)
    save_to_cache: bool = True
    allow_online: Optional[bool] = None
    force_refresh: bool = False


class ProductUpsertPayload(_StrictModel):
    name: str = Field(min_length=1, max_length=160)
    category: str = "Getränk"
    unit: Literal["ml", "g", "piece"] = "ml"
    standard_size: float = Field(gt=0.0, le=10000.0, allow_inf_nan=False)
    caffeine_per_100: Optional[float] = Field(default=None, ge=0.0, le=100000.0, allow_inf_nan=False)
    caffeine_per_standard_unit: Optional[float] = Field(
        default=None, ge=0.0, le=100000.0, allow_inf_nan=False
    )
    source: str = "manual"
    notes: str = ""


class IntakePayload(_StrictModel):
    profile_id: int
    product_id: Optional[int] = None
    product_name: str = Field(min_length=1, max_length=160)
    unit: Literal["ml", "g", "piece"] = "ml"
    standard_size: float = Field(gt=0.0, le=100000.0, allow_inf_nan=False)
    consumed_amount: float = Field(gt=0.0, le=100000.0, allow_inf_nan=False)
    consumed_percent: float = Field(gt=0.0, le=10000.0, allow_inf_nan=False)
    caffeine_mg: float = Field(ge=0.0, le=10000.0, allow_inf_nan=False)
    start_time_iso: str = Field(min_length=1, max_length=64)
    duration_minutes: float = Field(default=0.0, ge=0.0, le=600.0, allow_inf_nan=False)
    notes: str = ""


class OptimizePayload(_StrictModel):
    profile_id: int
    candidate_dose_mg: float = Field(ge=0.0, le=2000.0, allow_inf_nan=False)
    candidate_duration_minutes: float = Field(default=0.0, ge=0.0, le=600.0, allow_inf_nan=False)
    reference_time_iso: Optional[str] = None
    bedtime_iso: Optional[str] = None
    sleep_time: Optional[str] = None
    sleep_target_mg: Optional[float] = Field(default=None, ge=0.0, le=1000.0, allow_inf_nan=False)
    peak_margin_mg: float = Field(default=0.5, ge=0.0, le=100.0, allow_inf_nan=False)

    @field_validator("sleep_time")
    @classmethod
    def check_sleep_time(cls, value: Optional[str]) -> Optional[str]:
        return _validate_sleep_time(value)


class ConfigUpdatePayload(_StrictModel):
    enable_online_lookup: Optional[bool] = None
    llm_api_url: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None


def create_app(
    portable: bool | None = None,
    custom_dir: Path | str | None = None,
    seed_default_profile: bool = True,
    http_client: httpx.Client | None = None,
) -> FastAPI:
    """Erstellt und konfiguriert die FastAPI-Anwendung."""
    paths: AppPaths = resolve_app_paths(portable=portable, custom_dir=custom_dir)
    config: dict[str, Any] = load_config(paths)
    db = DatabaseManager(paths.db_path, seed_default_profile=seed_default_profile)
    guest_store = GuestSessionStore()
    lookup_service = ProductLookupService(db=db, config=config, http_client=http_client)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            lookup_service.close()
            db.checkpoint()

    app = FastAPI(
        title="Koffein-Intake & Pharmakokinetik",
        version=__version__,
        description="Plattformunabhängige Anwendung zur Erfassung und Optimierung der Koffeineinnahme",
        lifespan=lifespan,
    )
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.state.paths = paths
    app.state.db = db
    app.state.guest_store = guest_store
    app.state.lookup_service = lookup_service

    static_dir = Path(__file__).resolve().parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

    def _resolve_profile_and_intakes(
        profile_id: int,
        since_iso: str | None = None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if profile_id == GUEST_PROFILE_ID:
            items = guest_store.list_intakes()
            if since_iso:
                items = [i for i in items if str(i.get("start_time_iso", "")) >= since_iso]
            return guest_store.get_profile(), items
        profile = db.get_profile(profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
        return profile, db.list_intakes(profile_id, since_iso=since_iso)

    @app.get("/")
    async def index() -> HTMLResponse:
        index_path = static_dir / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="UI-Dateien nicht gefunden.")
        return HTMLResponse(
            index_path.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-cache"},
        )

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> Response:
        logo_path = static_dir / "logo.svg"
        if not logo_path.exists():
            raise HTTPException(status_code=404, detail="Logo nicht gefunden.")
        return Response(
            content=logo_path.read_bytes(),
            media_type="image/svg+xml",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/healthz")
    async def healthz() -> JSONResponse:
        db_ok = db.ping()
        payload = {
            "status": "ok" if db_ok else "degraded",
            "database": "ok" if db_ok else "error",
            "version": __version__,
        }
        return JSONResponse(status_code=200 if db_ok else 503, content=payload)

    @app.get("/api/status")
    async def get_status() -> dict[str, Any]:
        return {
            "status": "ok",
            "version": __version__,
            "os": platform.system(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "storage_mode": paths.mode,
            "data_dir": str(paths.data_dir),
            "db_path": str(paths.db_path),
            "config_path": str(paths.config_path),
            "enable_online_lookup": bool(config.get("enable_online_lookup", True)),
        }

    @app.get("/api/config")
    async def get_config() -> dict[str, Any]:
        return {
            "enable_online_lookup": bool(config.get("enable_online_lookup", True)),
            "llm_api_url": config.get("llm_api_url", ""),
            "llm_model": config.get("llm_model", "gpt-4o-mini"),
            "has_llm_api_key": bool(config.get("llm_api_key")),
        }

    @app.put("/api/config")
    async def update_config(payload: ConfigUpdatePayload) -> dict[str, Any]:
        updates = payload.model_dump(exclude_none=True)
        config.update(updates)
        save_config(paths, config)
        lookup_service.config = config
        return await get_config()

    # ------------------------------------------------------------------
    # Profiles & Guest Mode
    # ------------------------------------------------------------------
    def _resolve_active_profile_id() -> int:
        saved_id = config.get("default_profile_id")
        if saved_id is not None:
            try:
                pid = int(saved_id)
                if db.get_profile(pid) is not None:
                    return pid
            except (TypeError, ValueError):
                pass
        profiles = db.list_profiles()
        return int(profiles[0]["id"]) if profiles else GUEST_PROFILE_ID

    @app.get("/api/profiles")
    async def list_profiles() -> dict[str, Any]:
        return {
            "profiles": db.list_profiles(),
            "guest": guest_store.get_profile(),
            "active_profile_id": _resolve_active_profile_id(),
        }

    @app.put("/api/profiles/active")
    async def set_active_profile(payload: ActiveProfilePayload) -> dict[str, Any]:
        pid = int(payload.profile_id)
        if pid != GUEST_PROFILE_ID and db.get_profile(pid) is None:
            raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
        if pid != GUEST_PROFILE_ID:
            config["default_profile_id"] = pid
            save_config(paths, config)
        return {
            "active_profile_id": pid,
            "default_profile_id": config.get("default_profile_id"),
        }

    @app.post("/api/profiles")
    async def create_profile(payload: ProfilePayload) -> dict[str, Any]:
        created = db.create_profile(payload.model_dump())
        config["default_profile_id"] = created["id"]
        save_config(paths, config)
        return created

    @app.put("/api/profiles/{profile_id}")
    async def update_profile(profile_id: int, payload: ProfileUpdatePayload) -> dict[str, Any]:
        data = payload.model_dump(exclude_none=True)
        clear_custom = bool(data.pop("clear_custom_half_life", False))
        if clear_custom:
            data["custom_half_life_h"] = None

        if profile_id == GUEST_PROFILE_ID:
            return guest_store.update_profile(data)

        updated = db.update_profile(profile_id, data)
        if updated is None:
            raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
        return updated

    @app.delete("/api/profiles/{profile_id}")
    async def delete_profile(profile_id: int) -> dict[str, Any]:
        if profile_id == GUEST_PROFILE_ID:
            raise HTTPException(
                status_code=400, detail="Gastmodus kann nicht gelöscht, sondern nur zurückgesetzt werden."
            )
        deleted = db.delete_profile(profile_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
        if config.get("default_profile_id") == profile_id:
            remaining = db.list_profiles()
            config["default_profile_id"] = remaining[0]["id"] if remaining else None
            save_config(paths, config)
        return {"deleted": True, "id": profile_id}

    @app.post("/api/guest/reset")
    async def reset_guest() -> dict[str, Any]:
        return {"guest": guest_store.reset()}

    @app.post("/api/guest/save-as-profile")
    async def save_guest_as_profile(payload: GuestSavePayload) -> dict[str, Any]:
        created = guest_store.save_to_database(db, profile_name=payload.profile_name)
        config["default_profile_id"] = created["id"]
        save_config(paths, config)
        return created

    # ------------------------------------------------------------------
    # Products & Auto-Research
    # ------------------------------------------------------------------
    @app.get("/api/products")
    async def list_products(
        q: str = Query(default=""),
        limit: int = Query(default=50, ge=1, le=200),
    ) -> dict[str, Any]:
        return {"products": db.list_products(query=q, limit=limit)}

    @app.post("/api/products/research")
    async def research_product(payload: ProductResearchPayload) -> dict[str, Any]:
        try:
            return await _run_maybe_in_executor(
                lambda: lookup_service.research_product(
                    query=payload.query,
                    save_to_cache=payload.save_to_cache,
                    allow_online=payload.allow_online,
                    force_refresh=payload.force_refresh,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/products")
    async def upsert_product(payload: ProductUpsertPayload) -> dict[str, Any]:
        try:
            return db.upsert_product(payload.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Intakes
    # ------------------------------------------------------------------
    @app.get("/api/intakes")
    async def list_intakes(
        profile_id: int = Query(...),
        since_iso: Optional[str] = Query(default=None),
    ) -> dict[str, Any]:
        if since_iso is not None:
            _parse_iso_or_400(since_iso, "since_iso")
        _, intakes = _resolve_profile_and_intakes(profile_id, since_iso=since_iso)
        return {"intakes": intakes}

    @app.post("/api/intakes")
    async def add_intake(payload: IntakePayload) -> dict[str, Any]:
        _parse_iso_or_400(payload.start_time_iso, "start_time_iso")

        data = payload.model_dump()
        pid = int(data.pop("profile_id"))
        if pid == GUEST_PROFILE_ID:
            return guest_store.add_intake(data)
        if db.get_profile(pid) is None:
            raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
        return db.add_intake(pid, data)

    @app.put("/api/intakes/{intake_id}")
    async def update_intake(intake_id: int, payload: IntakePayload) -> dict[str, Any]:
        _parse_iso_or_400(payload.start_time_iso, "start_time_iso")

        data = payload.model_dump()
        pid = int(data.pop("profile_id"))
        if pid == GUEST_PROFILE_ID:
            updated = guest_store.update_intake(intake_id, data)
        else:
            if db.get_profile(pid) is None:
                raise HTTPException(status_code=404, detail="Profil nicht gefunden.")
            updated = db.update_intake(pid, intake_id, data)
        if updated is None:
            raise HTTPException(status_code=404, detail="Einnahme nicht gefunden.")
        return updated

    @app.delete("/api/intakes/{intake_id}")
    async def delete_intake(intake_id: int, profile_id: int = Query(...)) -> dict[str, Any]:
        if profile_id == GUEST_PROFILE_ID:
            deleted = guest_store.delete_intake(intake_id)
        else:
            deleted = db.delete_intake(profile_id, intake_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Einnahme nicht gefunden.")
        return {"deleted": True, "id": intake_id}

    # ------------------------------------------------------------------
    # Pharmacokinetics & Optimizer
    # ------------------------------------------------------------------
    @app.get("/api/pharmacokinetics/curve")
    async def get_pk_curve(
        profile_id: int = Query(...),
        reference_time_iso: Optional[str] = Query(default=None),
        step_minutes: int = Query(default=5, ge=1, le=30),
    ) -> dict[str, Any]:
        profile, intakes = _resolve_profile_and_intakes(profile_id)
        ref_dt = (
            _parse_iso_or_400(reference_time_iso, "reference_time_iso")
            if reference_time_iso is not None
            else None
        )
        return generate_pk_series(
            intakes=intakes,
            profile=profile,
            reference_time=ref_dt,
            step_minutes=step_minutes,
        )

    @app.post("/api/pharmacokinetics/optimize")
    async def optimize_timing(payload: OptimizePayload) -> dict[str, Any]:
        profile, intakes = _resolve_profile_and_intakes(payload.profile_id)
        ref_dt = (
            _parse_iso_or_400(payload.reference_time_iso, "reference_time_iso")
            if payload.reference_time_iso is not None
            else None
        )
        bed_dt = None
        if payload.bedtime_iso is not None:
            bed_dt = _parse_iso_or_400(payload.bedtime_iso, "bedtime_iso")
        elif payload.sleep_time:
            base_ref = ref_dt or datetime.now().replace(second=0, microsecond=0)
            bed_dt = resolve_next_bedtime(payload.sleep_time, base_ref)

        return optimize_drink_timing(
            intakes=intakes,
            profile=profile,
            candidate_dose_mg=payload.candidate_dose_mg,
            candidate_duration_minutes=payload.candidate_duration_minutes,
            reference_time=ref_dt,
            bedtime=bed_dt,
            sleep_target_mg=payload.sleep_target_mg,
            peak_margin_mg=payload.peak_margin_mg,
        )

    return app
