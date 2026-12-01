"""Pharmakokinetik-Engine (diskretisierte Bateman-Funktion) & Optimierungs-Solver."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any


def parse_iso_local(value: str) -> datetime:
    """Parst einen ISO-8601-Zeitstempel als lokale naive datetime."""
    cleaned = str(value).strip()
    if not cleaned:
        raise ValueError("Leerer Zeitstempel.")
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def resolve_next_bedtime(sleep_time_str: str, reference_time: datetime) -> datetime:
    """Ermittelt die nächste Schlafenszeit ('HH:MM') relativ zu ``reference_time``."""
    parts = sleep_time_str.strip().split(":")
    hour = int(parts[0]) if len(parts) >= 1 and parts[0].isdigit() else 23
    minute = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
    hour = max(0, min(23, hour))
    minute = max(0, min(59, minute))

    bedtime = reference_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if bedtime <= reference_time:
        bedtime += timedelta(days=1)
    return bedtime


def bateman_bolus(dt_hours: float, dose_mg: float, ka: float, ke: float) -> float:
    """Klassische Bateman-Funktion für einen Einzelbolus zum Zeitpunkt t=0.

    A(dt) = dose * (ka / (ka - ke)) * (exp(-ke * dt) - exp(-ka * dt))
    Mit Grenzfall-Behandlung für ka == ke.
    """
    if dt_hours <= 0.0 or dose_mg <= 0.0:
        return 0.0
    if abs(ka - ke) < 1e-6:
        val = dose_mg * ke * dt_hours * math.exp(-ke * dt_hours)
    else:
        val = (
            dose_mg
            * (ka / (ka - ke))
            * (math.exp(-ke * dt_hours) - math.exp(-ka * dt_hours))
        )
    return max(0.0, val)


def intake_contribution_at(
    target_time: datetime,
    start_time: datetime,
    duration_minutes: float,
    dose_mg: float,
    ka: float,
    ke: float,
) -> float:
    """Berechnet die aktive Koffeinmenge (mg) einer Einnahme zum Zeitpunkt ``target_time``.

    Bei ``duration_minutes > 0.5`` wird die Konsumdauer in N gleichgroße
    Teil-Boli über das Trinkintervall diskretisiert.
    """
    if dose_mg <= 0.0:
        return 0.0

    dur = max(0.0, float(duration_minutes))
    if dur <= 0.5:
        dt_hours = (target_time - start_time).total_seconds() / 3600.0
        return bateman_bolus(dt_hours, dose_mg, ka, ke)

    n_steps = max(12, min(120, math.ceil(dur)))
    sub_dose = dose_mg / n_steps
    total = 0.0
    for idx in range(n_steps):
        offset_min = ((idx + 0.5) / n_steps) * dur
        sub_start = start_time + timedelta(minutes=offset_min)
        dt_hours = (target_time - sub_start).total_seconds() / 3600.0
        if dt_hours > 0.0:
            total += bateman_bolus(dt_hours, sub_dose, ka, ke)
    return total


def evaluate_total_caffeine(
    target_time: datetime,
    intakes: list[dict[str, Any]],
    ka: float,
    ke: float,
) -> float:
    """Superposition aller aktiven Einnahmen zum Zeitpunkt ``target_time`` in mg."""
    total = 0.0
    for intake in intakes:
        try:
            start_dt = parse_iso_local(str(intake["start_time_iso"]))
            dur_min = float(intake.get("duration_minutes") or 0.0)
            dose_mg = float(intake.get("caffeine_mg") or 0.0)
        except (KeyError, TypeError, ValueError):
            continue
        if not (math.isfinite(dur_min) and math.isfinite(dose_mg)):
            continue
        total += intake_contribution_at(
            target_time=target_time,
            start_time=start_dt,
            duration_minutes=dur_min,
            dose_mg=dose_mg,
            ka=ka,
            ke=ke,
        )
    return total


def _isolated_drink_peak(
    dose_mg: float,
    duration_minutes: float,
    ka: float,
    ke: float,
) -> tuple[float, float]:
    """Ermittelt (Peak-mg, Zeit-Offset-in-Minuten) eines einzelnen Getränks."""
    if dose_mg <= 0.0:
        return 0.0, 0.0
    anchor = datetime(2026, 1, 1, 0, 0, 0)
    search_end_min = max(120.0, float(duration_minutes) + 360.0)
    best_mg = 0.0
    best_min = 0.0

    step = 2.0
    t_min = 0.0
    while t_min <= search_end_min:
        val = intake_contribution_at(
            anchor + timedelta(minutes=t_min),
            anchor,
            duration_minutes,
            dose_mg,
            ka,
            ke,
        )
        if val > best_mg:
            best_mg = val
            best_min = t_min
        t_min += step

    # Feinauflösung um das Maximum auf 0,25-Minuten-Basis
    low = max(0.0, best_min - step)
    high = min(search_end_min, best_min + step)
    t_min = low
    while t_min <= high:
        val = intake_contribution_at(
            anchor + timedelta(minutes=t_min),
            anchor,
            duration_minutes,
            dose_mg,
            ka,
            ke,
        )
        if val > best_mg:
            best_mg = val
            best_min = t_min
        t_min += 0.25

    return best_mg, best_min


def _find_peak_in_window(
    intakes: list[dict[str, Any]],
    start_dt: datetime,
    end_dt: datetime,
    ka: float,
    ke: float,
    coarse_minutes: int = 5,
) -> tuple[float, datetime]:
    """Findet das Maximum von ``evaluate_total_caffeine`` in ``[start_dt, end_dt]``."""
    if not intakes or end_dt <= start_dt:
        return 0.0, start_dt

    best_val = -1.0
    best_dt = start_dt
    cur = start_dt
    delta = timedelta(minutes=coarse_minutes)
    while cur <= end_dt:
        val = evaluate_total_caffeine(cur, intakes, ka, ke)
        if val > best_val:
            best_val = val
            best_dt = cur
        cur += delta

    # Feinscan (+/- coarse_minutes in 1-Minuten-Schritten)
    fine_start = max(start_dt, best_dt - delta)
    fine_end = min(end_dt, best_dt + delta)
    cur = fine_start
    one_min = timedelta(minutes=1)
    while cur <= fine_end:
        val = evaluate_total_caffeine(cur, intakes, ka, ke)
        if val > best_val:
            best_val = val
            best_dt = cur
        cur += one_min

    return max(0.0, best_val), best_dt


def _max_after_start_with_candidate(
    start_dt: datetime,
    existing_intakes: list[dict[str, Any]],
    candidate_dose_mg: float,
    candidate_duration_minutes: float,
    ka: float,
    ke: float,
    horizon_end: datetime,
) -> float:
    """Berechnet das Maximum von (Bestand + Kandidat) ab ``start_dt``."""
    cand_entry = {
        "start_time_iso": start_dt.isoformat(),
        "duration_minutes": candidate_duration_minutes,
        "caffeine_mg": candidate_dose_mg,
    }
    combined = [*existing_intakes, cand_entry]
    local_end = max(
        horizon_end,
        start_dt + timedelta(minutes=candidate_duration_minutes) + timedelta(hours=6),
    )

    # Grobscan in 5-Minuten-Schritten im relevanten Peak-Bereich um start_dt
    peak_window_end = min(
        local_end,
        start_dt + timedelta(minutes=candidate_duration_minutes) + timedelta(hours=5),
    )
    best_val = 0.0
    best_t = start_dt

    cur = start_dt
    step = timedelta(minutes=5)
    while cur <= peak_window_end:
        val = evaluate_total_caffeine(cur, combined, ka, ke)
        if val > best_val:
            best_val = val
            best_t = cur
        cur += step

    # Falls spätere bestehende Einnahmen existieren, diese auch prüfen
    for item in existing_intakes:
        try:
            ex_start = parse_iso_local(str(item["start_time_iso"]))
            ex_dur = max(0.0, float(item.get("duration_minutes") or 0.0))
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(ex_dur):
            ex_dur = 0.0
        if ex_start > peak_window_end:
            ex_check_end = min(
                local_end,
                ex_start + timedelta(minutes=ex_dur) + timedelta(hours=3),
            )
            c2 = ex_start
            while c2 <= ex_check_end:
                val = evaluate_total_caffeine(c2, combined, ka, ke)
                if val > best_val:
                    best_val = val
                    best_t = c2
                c2 += step

    # 1-Minuten-Feinscan um best_t
    f_start = max(start_dt, best_t - step)
    f_end = min(local_end, best_t + step)
    cur = f_start
    while cur <= f_end:
        val = evaluate_total_caffeine(cur, combined, ka, ke)
        if val > best_val:
            best_val = val
        cur += timedelta(minutes=1)

    return best_val


def _max_at_and_after_bedtime(
    start_dt: datetime,
    bedtime: datetime,
    existing_intakes: list[dict[str, Any]],
    candidate_dose_mg: float,
    candidate_duration_minutes: float,
    ka: float,
    ke: float,
) -> float:
    """Maximum der aktiven Koffeinmenge ab ``bedtime`` (verhindert späte Resorptions-Peaks im Schlaf)."""
    cand_entry = {
        "start_time_iso": start_dt.isoformat(),
        "duration_minutes": candidate_duration_minutes,
        "caffeine_mg": candidate_dose_mg,
    }
    combined = [*existing_intakes, cand_entry]
    check_end = bedtime + timedelta(hours=6)
    best = evaluate_total_caffeine(bedtime, combined, ka, ke)
    cur = bedtime + timedelta(minutes=5)
    while cur <= check_end:
        val = evaluate_total_caffeine(cur, combined, ka, ke)
        if val > best:
            best = val
        cur += timedelta(minutes=5)
    return best


def _filter_relevant_intakes(
    intakes: list[dict[str, Any]],
    window_start: datetime,
    eff_t_half: float,
) -> list[dict[str, Any]]:
    """Filtert Einnahmen auf den pharmakokinetisch relevanten Lookback vor ``window_start``.

    Nach ~10 Halbwertszeiten (mind. 72 h) sind < 0,1 % einer Dosis aktiv; ältere historische
    Einträge bleiben in der Datenbank erhalten, verlangsamen aber keine Kurvenberechnung.
    """
    lookback_hours = max(72.0, math.ceil(10.0 * max(1.0, float(eff_t_half))))
    cutoff = window_start - timedelta(hours=lookback_hours)
    relevant: list[dict[str, Any]] = []
    for item in intakes:
        try:
            start_dt = parse_iso_local(str(item["start_time_iso"]))
        except (KeyError, ValueError):
            continue
        dur_min = max(0.0, float(item.get("duration_minutes", 0.0)))
        if start_dt + timedelta(minutes=dur_min) >= cutoff:
            relevant.append(item)
    return relevant


def generate_pk_series(
    intakes: list[dict[str, Any]],
    profile: dict[str, Any],
    reference_time: datetime | None = None,
    window_start: datetime | None = None,
    window_end: datetime | None = None,
    step_minutes: int = 5,
    preview_intake: dict[str, Any] | None = None,
    bedtime: datetime | None = None,
) -> dict[str, Any]:
    """Erzeugt Zeitreihen (mg & mg/l) und Kennzahlen für Dashboard & Graph."""
    ref = (reference_time or datetime.now()).replace(second=0, microsecond=0)
    ka = float(profile.get("absorption_ka_per_h", 3.0))
    eff_t_half = float(profile.get("effective_half_life_h", 4.5))
    ke = math.log(2.0) / eff_t_half
    vd_l = max(1.0, float(profile.get("volume_of_distribution_l", 45.0)))

    bed_dt = bedtime or resolve_next_bedtime(str(profile.get("sleep_time", "23:00")), ref)

    day_start = ref.replace(hour=0, minute=0, second=0, microsecond=0)
    if window_start is None:
        window_start = day_start

    relevant_intakes = _filter_relevant_intakes(intakes, window_start, eff_t_half)
    relevant_starts = [parse_iso_local(str(i["start_time_iso"])) for i in relevant_intakes]
    if preview_intake is not None:
        relevant_starts.append(parse_iso_local(str(preview_intake["start_time_iso"])))

    if window_end is None:
        latest = max(relevant_starts) if relevant_starts else ref
        latest_capped = min(latest, ref + timedelta(days=2))
        window_end = max(
            day_start + timedelta(hours=28),
            bed_dt + timedelta(hours=4),
            latest_capped + timedelta(hours=12),
        )

    step = max(1, int(step_minutes))
    timestamps: list[str] = []
    active_mg: list[float] = []
    plasma_mg_l: list[float] = []
    preview_mg: list[float] = []
    preview_plasma_mg_l: list[float] = []

    combined_for_preview = (
        [*relevant_intakes, preview_intake] if preview_intake is not None else None
    )

    cur = window_start
    while cur <= window_end:
        val_mg = evaluate_total_caffeine(cur, relevant_intakes, ka, ke)
        timestamps.append(cur.isoformat())
        active_mg.append(round(val_mg, 2))
        plasma_mg_l.append(round(val_mg / vd_l, 3))

        if combined_for_preview is not None:
            p_mg = evaluate_total_caffeine(cur, combined_for_preview, ka, ke)
            preview_mg.append(round(p_mg, 2))
            preview_plasma_mg_l.append(round(p_mg / vd_l, 3))

        cur += timedelta(minutes=step)

    current_mg = evaluate_total_caffeine(ref, relevant_intakes, ka, ke)
    daily_peak_mg, daily_peak_dt = _find_peak_in_window(
        relevant_intakes, window_start, window_end, ka, ke, coarse_minutes=step
    )
    sleep_mg = evaluate_total_caffeine(bed_dt, relevant_intakes, ka, ke)

    next_day = day_start + timedelta(days=1)
    daily_total_dose_mg = sum(
        max(0.0, float(item.get("caffeine_mg", 0.0)))
        for item in relevant_intakes
        if day_start <= parse_iso_local(str(item["start_time_iso"])) < next_day
    )
    max_daily_dose_mg = max(25.0, float(profile.get("max_daily_dose_mg") or 400.0))
    remaining_daily_dose_mg = round(max_daily_dose_mg - daily_total_dose_mg, 2)
    daily_dose_percent = round((daily_total_dose_mg / max_daily_dose_mg) * 100.0, 1)

    return {
        "reference_time_iso": ref.isoformat(),
        "window_start_iso": window_start.isoformat(),
        "window_end_iso": window_end.isoformat(),
        "step_minutes": step,
        "timestamps": timestamps,
        "active_mg": active_mg,
        "plasma_mg_l": plasma_mg_l,
        "has_preview": preview_intake is not None,
        "preview_mg": preview_mg,
        "preview_plasma_mg_l": preview_plasma_mg_l,
        "summary": {
            "current_active_mg": round(current_mg, 2),
            "current_plasma_mg_l": round(current_mg / vd_l, 3),
            "daily_peak_mg": round(daily_peak_mg, 2),
            "daily_peak_plasma_mg_l": round(daily_peak_mg / vd_l, 3),
            "daily_peak_time_iso": daily_peak_dt.isoformat() if daily_peak_mg > 0 else None,
            "sleep_time_iso": bed_dt.isoformat(),
            "caffeine_at_sleep_mg": round(sleep_mg, 2),
            "plasma_at_sleep_mg_l": round(sleep_mg / vd_l, 3),
            "effective_half_life_h": round(eff_t_half, 2),
            "volume_of_distribution_l": round(vd_l, 2),
            "ke_per_h": round(ke, 4),
            "ka_per_h": round(ka, 3),
            "daily_total_dose_mg": round(daily_total_dose_mg, 2),
            "max_daily_dose_mg": round(max_daily_dose_mg, 1),
            "remaining_daily_dose_mg": remaining_daily_dose_mg,
            "daily_dose_percent": daily_dose_percent,
            "daily_dose_exceeded": daily_total_dose_mg > max_daily_dose_mg,
        },
    }


def optimize_drink_timing(
    intakes: list[dict[str, Any]],
    profile: dict[str, Any],
    candidate_dose_mg: float,
    candidate_duration_minutes: float = 0.0,
    reference_time: datetime | None = None,
    bedtime: datetime | None = None,
    sleep_target_mg: float | None = None,
    peak_margin_mg: float = 0.5,
) -> dict[str, Any]:
    """Optimierungs-Rechner für (a) Peak-Cap und (b) Schlafenszeit-Zielwert."""
    ref = (reference_time or datetime.now()).replace(second=0, microsecond=0)
    ka = float(profile.get("absorption_ka_per_h", 3.0))
    eff_t_half = float(profile.get("effective_half_life_h", 4.5))
    ke = math.log(2.0) / eff_t_half
    vd_l = max(1.0, float(profile.get("volume_of_distribution_l", 45.0)))

    dose_mg = max(0.0, float(candidate_dose_mg))
    dur_min = max(0.0, float(candidate_duration_minutes))
    bed_dt = bedtime or resolve_next_bedtime(str(profile.get("sleep_time", "23:00")), ref)
    target_sleep_mg = (
        float(profile.get("sleep_threshold_mg", 40.0))
        if sleep_target_mg is None
        else max(0.0, float(sleep_target_mg))
    )

    day_start = ref.replace(hour=0, minute=0, second=0, microsecond=0)
    intakes = _filter_relevant_intakes(intakes, day_start, eff_t_half)
    if intakes:
        latest_ex = max(parse_iso_local(str(i["start_time_iso"])) for i in intakes)
        search_start = day_start
        horizon_end = max(
            ref + timedelta(hours=36),
            min(latest_ex, ref + timedelta(days=2)) + timedelta(hours=24),
        )
    else:
        search_start = day_start
        horizon_end = ref + timedelta(hours=36)

    existing_peak_mg, existing_peak_dt = _find_peak_in_window(
        intakes, search_start, horizon_end, ka, ke, coarse_minutes=2
    )
    single_peak_mg, _ = _isolated_drink_peak(dose_mg, dur_min, ka, ke)

    # ------------------------------------------------------------------
    # (a) Peak-Cap-Optimierung: Knapp unter bisherigem Tages-Peak bleiben
    # ------------------------------------------------------------------
    peak_result: dict[str, Any]
    if dose_mg <= 0.0:
        peak_result = {
            "feasible": True,
            "status": "zero_dose",
            "earliest_time_iso": ref.isoformat(),
            "wait_minutes": 0,
            "existing_peak_mg": round(existing_peak_mg, 2),
            "target_cap_mg": round(existing_peak_mg, 2),
            "single_drink_peak_mg": 0.0,
            "projected_peak_mg": round(existing_peak_mg, 2),
            "projected_peak_plasma_mg_l": round(existing_peak_mg / vd_l, 3),
            "max_allowed_dose_mg": 0.0,
            "max_allowed_percent": 100.0,
            "message": "Produkt enthält 0 mg Koffein – sofort ohne Anstieg konsumierbar.",
        }
    elif existing_peak_mg <= 0.05:
        peak_result = {
            "feasible": True,
            "status": "no_existing_peak",
            "earliest_time_iso": ref.isoformat(),
            "wait_minutes": 0,
            "existing_peak_mg": 0.0,
            "target_cap_mg": round(single_peak_mg, 2),
            "single_drink_peak_mg": round(single_peak_mg, 2),
            "projected_peak_mg": round(single_peak_mg, 2),
            "projected_peak_plasma_mg_l": round(single_peak_mg / vd_l, 3),
            "max_allowed_dose_mg": round(dose_mg, 2),
            "max_allowed_percent": 100.0,
            "message": "Bisher kein Tages-Peak vorhanden: Dieses Getränk setzt den initialen Tages-Peak.",
        }
    else:
        target_cap = max(0.0, existing_peak_mg - peak_margin_mg)
        if single_peak_mg > target_cap:
            ratio = target_cap / single_peak_mg if single_peak_mg > 0 else 0.0
            max_dose = round(dose_mg * ratio, 1)
            max_pct = round(ratio * 100.0, 1)
            peak_result = {
                "feasible": False,
                "status": "exceeds_peak_alone",
                "earliest_time_iso": None,
                "wait_minutes": None,
                "existing_peak_mg": round(existing_peak_mg, 2),
                "existing_peak_time_iso": existing_peak_dt.isoformat(),
                "target_cap_mg": round(target_cap, 2),
                "single_drink_peak_mg": round(single_peak_mg, 2),
                "projected_peak_mg": round(single_peak_mg, 2),
                "projected_peak_plasma_mg_l": round(single_peak_mg / vd_l, 3),
                "max_allowed_dose_mg": max_dose,
                "max_allowed_percent": max_pct,
                "message": (
                    f"100 % der gewählten Dosis (Eigen-Peak {single_peak_mg:.1f} mg) übersteigen den "
                    f"bisherigen Tages-Peak ({existing_peak_mg:.1f} mg) selbst bei 0 mg Restkoffein. "
                    f"Maximal erlaubte Menge für Peak-Limit: {max_pct:.1f} % ({max_dose:.1f} mg)."
                ),
            }
        else:
            # Prüfe sofortigen Zeitpunkt t_ref
            peak_at_ref = _max_after_start_with_candidate(
                ref, intakes, dose_mg, dur_min, ka, ke, horizon_end
            )
            if peak_at_ref <= target_cap:
                earliest_dt = ref
                proj_peak = peak_at_ref
            else:
                # Grobscan in 5-Minuten-Schritten bis +48h
                max_scan = ref + timedelta(hours=48)
                t_prev = ref
                t_curr = ref + timedelta(minutes=5)
                found = False
                while t_curr <= max_scan:
                    p_val = _max_after_start_with_candidate(
                        t_curr, intakes, dose_mg, dur_min, ka, ke, horizon_end
                    )
                    if p_val <= target_cap:
                        found = True
                        break
                    t_prev = t_curr
                    t_curr += timedelta(minutes=5)

                if not found:
                    earliest_dt = None
                    proj_peak = p_val
                else:
                    # Bisektion auf < 15 Sekunden Genauigkeit, Aufrunden auf volle Minute
                    lo = t_prev
                    hi = t_curr
                    for _ in range(10):
                        mid = lo + (hi - lo) / 2
                        p_mid = _max_after_start_with_candidate(
                            mid, intakes, dose_mg, dur_min, ka, ke, horizon_end
                        )
                        if p_mid <= target_cap:
                            hi = mid
                        else:
                            lo = mid
                    # Auf nächste volle Minute aufrunden, um Grenze strikt einzuhalten
                    if hi.second > 0 or hi.microsecond > 0:
                        hi = hi.replace(second=0, microsecond=0) + timedelta(minutes=1)
                    earliest_dt = hi
                    proj_peak = _max_after_start_with_candidate(
                        earliest_dt, intakes, dose_mg, dur_min, ka, ke, horizon_end
                    )

            if earliest_dt is not None:
                wait_min = max(0, round((earliest_dt - ref).total_seconds() / 60.0))
                peak_result = {
                    "feasible": True,
                    "status": "ok",
                    "earliest_time_iso": earliest_dt.isoformat(),
                    "wait_minutes": wait_min,
                    "existing_peak_mg": round(existing_peak_mg, 2),
                    "existing_peak_time_iso": existing_peak_dt.isoformat(),
                    "target_cap_mg": round(target_cap, 2),
                    "single_drink_peak_mg": round(single_peak_mg, 2),
                    "projected_peak_mg": round(proj_peak, 2),
                    "projected_peak_plasma_mg_l": round(proj_peak / vd_l, 3),
                    "max_allowed_dose_mg": round(dose_mg, 2),
                    "max_allowed_percent": 100.0,
                    "message": (
                        f"Frühestmöglicher Trinkzeitpunkt um {earliest_dt.strftime('%H:%M')} Uhr "
                        f"(in {wait_min} Min.) – neuer Peak {proj_peak:.1f} mg bleibt unter "
                        f"dem bisherigen Tages-Peak ({existing_peak_mg:.1f} mg)."
                    ),
                }
            else:
                peak_result = {
                    "feasible": False,
                    "status": "unreachable_within_48h",
                    "earliest_time_iso": None,
                    "wait_minutes": None,
                    "existing_peak_mg": round(existing_peak_mg, 2),
                    "target_cap_mg": round(target_cap, 2),
                    "single_drink_peak_mg": round(single_peak_mg, 2),
                    "projected_peak_mg": round(proj_peak, 2),
                    "projected_peak_plasma_mg_l": round(proj_peak / vd_l, 3),
                    "max_allowed_dose_mg": round(dose_mg, 2),
                    "max_allowed_percent": 100.0,
                    "message": "Innerhalb von 48 Stunden wird das Peak-Limit nicht erreicht.",
                }

    # ------------------------------------------------------------------
    # (b) Schlafenszeit-Optimierung: Bis Schlafenszeit unter Zielwert fallen
    # ------------------------------------------------------------------
    existing_at_sleep = _max_at_and_after_bedtime(
        bed_dt, bed_dt, intakes, 0.0, 0.0, ka, ke
    )
    existing_only_at_bed = evaluate_total_caffeine(bed_dt, intakes, ka, ke)

    if dose_mg <= 0.0:
        sleep_feasible_now = existing_at_sleep <= target_sleep_mg
        sleep_result: dict[str, Any] = {
            "feasible_at_reference": sleep_feasible_now,
            "status": "zero_dose",
            "bedtime_iso": bed_dt.isoformat(),
            "target_mg": round(target_sleep_mg, 2),
            "existing_at_bedtime_mg": round(existing_only_at_bed, 2),
            "total_at_bedtime_if_now_mg": round(existing_only_at_bed, 2),
            "earliest_time_iso": ref.isoformat() if sleep_feasible_now else None,
            "latest_time_iso": bed_dt.isoformat() if sleep_feasible_now else None,
            "max_allowed_dose_mg": 0.0,
            "max_allowed_percent": 100.0,
            "falls_below_target_time_iso": None,
            "message": "Produkt enthält 0 mg Koffein – ohne Auswirkung auf den Schlaf-Zielwert.",
        }
    else:
        total_at_or_after_bed_now = _max_at_and_after_bedtime(
            ref, bed_dt, intakes, dose_mg, dur_min, ka, ke
        )
        total_at_bed_if_now = evaluate_total_caffeine(
            bed_dt,
            [
                *intakes,
                {
                    "start_time_iso": ref.isoformat(),
                    "duration_minutes": dur_min,
                    "caffeine_mg": dose_mg,
                },
            ],
            ka,
            ke,
        )

        # Prüfe ob eine Einnahme zwischen ref und bed_dt den Zielwert einhält
        if total_at_or_after_bed_now <= target_sleep_mg:
            # Suche spätestmöglichen Startzeitpunkt (Deadline) in [ref, bed_dt]
            t_pass = ref
            t_curr = ref + timedelta(minutes=5)
            t_fail: datetime | None = None
            while t_curr <= bed_dt:
                val = _max_at_and_after_bedtime(
                    t_curr, bed_dt, intakes, dose_mg, dur_min, ka, ke
                )
                if val <= target_sleep_mg:
                    t_pass = t_curr
                    t_curr += timedelta(minutes=5)
                else:
                    t_fail = t_curr
                    break

            if t_fail is None:
                latest_dt = bed_dt
            else:
                lo = t_pass
                hi = t_fail
                for _ in range(10):
                    mid = lo + (hi - lo) / 2
                    if (
                        _max_at_and_after_bedtime(
                            mid, bed_dt, intakes, dose_mg, dur_min, ka, ke
                        )
                        <= target_sleep_mg
                    ):
                        lo = mid
                    else:
                        hi = mid
                latest_dt = lo.replace(second=0, microsecond=0)

            sleep_result = {
                "feasible_at_reference": True,
                "status": "ok",
                "bedtime_iso": bed_dt.isoformat(),
                "target_mg": round(target_sleep_mg, 2),
                "existing_at_bedtime_mg": round(existing_only_at_bed, 2),
                "total_at_bedtime_if_now_mg": round(total_at_bed_if_now, 2),
                "earliest_time_iso": ref.isoformat(),
                "latest_time_iso": latest_dt.isoformat(),
                "max_allowed_dose_mg": round(dose_mg, 2),
                "max_allowed_percent": 100.0,
                "falls_below_target_time_iso": None,
                "message": (
                    f"Ab sofort bis spätestens {latest_dt.strftime('%H:%M')} Uhr trinkbar – "
                    f"Wert zur Schlafenszeit ({bed_dt.strftime('%H:%M')} Uhr) bleibt ≤ {target_sleep_mg:.1f} mg "
                    f"(bei sofortigem Start: {total_at_bed_if_now:.1f} mg)."
                ),
            }
        else:
            # Ab ref ist 100 % bis zur gewählten Schlafenszeit nicht mehr unter target_sleep_mg abzubauen.
            # Berechne: (1) Max. erlaubte Dosis ab ref, (2) Wann bei Konsum ab ref der Zielwert erreicht wird,
            # (3) Wie früh man vor bed_dt hätte trinken müssen.
            if existing_at_sleep >= target_sleep_mg:
                max_dose_sleep = 0.0
                max_pct_sleep = 0.0
            else:
                cand_peak_from_bed = _max_at_and_after_bedtime(
                    ref, bed_dt, [], dose_mg, dur_min, ka, ke
                )
                headroom = max(0.0, target_sleep_mg - existing_at_sleep)
                ratio = min(1.0, headroom / cand_peak_from_bed) if cand_peak_from_bed > 0 else 0.0
                max_dose_sleep = round(dose_mg * ratio, 1)
                max_pct_sleep = round(ratio * 100.0, 1)

            # Wann fällt der Pegel unter target_sleep_mg, falls man jetzt (ref) trinkt?
            combined_now = [
                *intakes,
                {
                    "start_time_iso": ref.isoformat(),
                    "duration_minutes": dur_min,
                    "caffeine_mg": dose_mg,
                },
            ]
            # Suche ab nach dem erwarteten Peak von combined_now
            scan_start = max(
                bed_dt,
                ref + timedelta(minutes=dur_min) + timedelta(minutes=30),
            )
            falls_below_dt: datetime | None = None
            t_scan = scan_start
            scan_limit = ref + timedelta(hours=48)
            while t_scan <= scan_limit:
                if evaluate_total_caffeine(t_scan, combined_now, ka, ke) <= target_sleep_mg:
                    falls_below_dt = t_scan.replace(second=0, microsecond=0)
                    break
                t_scan += timedelta(minutes=5)

            sleep_result = {
                "feasible_at_reference": False,
                "status": "too_late_for_bedtime",
                "bedtime_iso": bed_dt.isoformat(),
                "target_mg": round(target_sleep_mg, 2),
                "existing_at_bedtime_mg": round(existing_only_at_bed, 2),
                "total_at_bedtime_if_now_mg": round(total_at_bed_if_now, 2),
                "earliest_time_iso": None,
                "latest_time_iso": None,
                "max_allowed_dose_mg": max_dose_sleep,
                "max_allowed_percent": max_pct_sleep,
                "falls_below_target_time_iso": (
                    falls_below_dt.isoformat() if falls_below_dt else None
                ),
                "message": (
                    f"Für Schlafenszeit {bed_dt.strftime('%H:%M')} Uhr bereits zu spät für 100 % "
                    f"(Prognose bei sofortigem Konsum: {total_at_bed_if_now:.1f} mg > {target_sleep_mg:.1f} mg). "
                    f"Jetzt noch möglich: max. {max_pct_sleep:.1f} % ({max_dose_sleep:.1f} mg)"
                    + (
                        f" — bei 100 % ab jetzt fällt der Wert erst um {falls_below_dt.strftime('%d.%m. %H:%M')} Uhr unter {target_sleep_mg:.0f} mg."
                        if falls_below_dt
                        else "."
                    )
                ),
            }

    # ------------------------------------------------------------------
    # Kombinierte Empfehlung (a + b) & Vorschau-Zeitpunkt
    # ------------------------------------------------------------------
    recommended_start_iso: str | None = None
    combined_feasible = False
    combined_message = ""

    p_earliest = (
        parse_iso_local(peak_result["earliest_time_iso"])
        if peak_result.get("earliest_time_iso")
        else None
    )
    s_latest = (
        parse_iso_local(sleep_result["latest_time_iso"])
        if sleep_result.get("latest_time_iso")
        else None
    )

    if p_earliest is not None and s_latest is not None:
        if p_earliest <= s_latest:
            combined_feasible = True
            recommended_start_iso = p_earliest.isoformat()
            combined_message = (
                f"Optimales Zeitfenster: {p_earliest.strftime('%H:%M')} bis {s_latest.strftime('%H:%M')} Uhr. "
                f"Frühester Start ({p_earliest.strftime('%H:%M')} Uhr) erfüllt beide Bedingungen gleichzeitig."
            )
        else:
            combined_feasible = False
            recommended_start_iso = p_earliest.isoformat()
            combined_message = (
                f"Zielkonflikt: Für das Peak-Limit müsste bis {p_earliest.strftime('%H:%M')} Uhr gewartet werden, "
                f"die Schlaf-Deadline endet jedoch schon um {s_latest.strftime('%H:%M')} Uhr."
            )
    elif p_earliest is not None:
        recommended_start_iso = p_earliest.isoformat()
        combined_message = peak_result["message"]
    elif s_latest is not None:
        recommended_start_iso = ref.isoformat()
        combined_message = sleep_result["message"]
    else:
        recommended_start_iso = ref.isoformat()
        combined_message = "Weder Peak-Cap noch Schlaf-Zielwert mit 100 % Dosis ab sofort erfüllbar – reduzierte Menge empfohlen."

    preview_intake = None
    if recommended_start_iso is not None and dose_mg > 0.0:
        preview_intake = {
            "start_time_iso": recommended_start_iso,
            "duration_minutes": dur_min,
            "caffeine_mg": dose_mg,
        }

    series = generate_pk_series(
        intakes=intakes,
        profile=profile,
        reference_time=ref,
        bedtime=bed_dt,
        preview_intake=preview_intake,
    )

    return {
        "reference_time_iso": ref.isoformat(),
        "candidate_dose_mg": round(dose_mg, 2),
        "candidate_duration_minutes": round(dur_min, 1),
        "peak_optimization": peak_result,
        "sleep_optimization": sleep_result,
        "combined": {
            "feasible_both": combined_feasible,
            "recommended_start_time_iso": recommended_start_iso,
            "message": combined_message,
        },
        "preview_curve": series,
    }
