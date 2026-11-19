"""Tests für die Bateman-Pharmakokinetik-Engine und den Optimierungs-Rechner."""

from __future__ import annotations

from datetime import datetime, timedelta

from koffein_intake.database import enrich_profile
from koffein_intake.pharmacokinetics import (
    bateman_bolus,
    evaluate_total_caffeine,
    generate_pk_series,
    intake_contribution_at,
    optimize_drink_timing,
)


def _sample_profile() -> dict:
    return enrich_profile(
        {
            "id": 1,
            "name": "Tester",
            "gender": "m",
            "weight_kg": 80.0,
            "height_cm": 180.0,
            "age": 30,
            "base_half_life_h": 4.5,
            "is_smoker": False,
            "oral_contraceptives": False,
            "habituation": "low",
            "custom_half_life_h": None,
            "absorption_ka_per_h": 3.0,
            "sleep_time": "23:00",
            "sleep_threshold_mg": 40.0,
        }
    )


def test_bateman_bolus_properties_and_ka_equals_ke_edge_case() -> None:
    assert bateman_bolus(0.0, 100.0, 3.0, 0.15) == 0.0
    assert bateman_bolus(-1.0, 100.0, 3.0, 0.15) == 0.0

    # Steigt an und fällt wieder ab
    val_30m = bateman_bolus(0.5, 100.0, 3.0, 0.15)
    val_1h = bateman_bolus(1.0, 100.0, 3.0, 0.15)
    val_10h = bateman_bolus(10.0, 100.0, 3.0, 0.15)
    assert val_30m > 0.0
    assert val_1h > val_30m
    assert val_10h < val_1h

    # Grenzfall ka == ke darf keine Division durch 0 auslösen
    val_equal = bateman_bolus(1.0, 100.0, 0.5, 0.5)
    assert val_equal > 0.0


def test_discretized_drinking_duration_shifts_and_flattens_peak() -> None:
    start = datetime(2026, 11, 14, 10, 0, 0)
    ka = 3.0
    ke = 0.693147 / 4.5

    bolus_peak = max(
        intake_contribution_at(
            start + timedelta(minutes=m), start, 0.0, 160.0, ka, ke
        )
        for m in range(0, 180, 2)
    )
    sip_peak = max(
        intake_contribution_at(
            start + timedelta(minutes=m), start, 45.0, 160.0, ka, ke
        )
        for m in range(0, 180, 2)
    )
    assert bolus_peak > sip_peak

    # Bei t = start + 15 Min ist noch nicht die volle Trinkmenge aufgenommen
    at_15m_sip = intake_contribution_at(
        start + timedelta(minutes=15), start, 45.0, 160.0, ka, ke
    )
    at_15m_bolus = intake_contribution_at(
        start + timedelta(minutes=15), start, 0.0, 160.0, ka, ke
    )
    assert at_15m_sip < at_15m_bolus


def test_pk_series_plasma_concentration_calculation() -> None:
    profile = _sample_profile()
    intakes = [
        {
            "product_name": "Monster Energy",
            "start_time_iso": "2026-11-14T09:00:00",
            "duration_minutes": 30.0,
            "caffeine_mg": 160.0,
        }
    ]
    ref = datetime(2026, 11, 14, 10, 0, 0)
    series = generate_pk_series(intakes, profile, reference_time=ref)

    vd = profile["volume_of_distribution_l"]
    cur_mg = series["summary"]["current_active_mg"]
    cur_plasma = series["summary"]["current_plasma_mg_l"]
    assert cur_mg > 100.0
    assert abs(cur_plasma - (cur_mg / vd)) < 0.01


def test_optimizer_peak_cap_and_sleep_threshold() -> None:
    profile = _sample_profile()
    # Morgens 08:00 Uhr: 160 mg Monster Energy
    intakes = [
        {
            "product_name": "Monster Energy",
            "start_time_iso": "2026-11-14T08:00:00",
            "duration_minutes": 20.0,
            "caffeine_mg": 160.0,
        }
    ]
    ref = datetime(2026, 11, 14, 10, 0, 0)
    bedtime = datetime(2026, 11, 14, 23, 0, 0)

    # Zweites Getränk mit 80 mg (z. B. Red Bull oder halbe Monster-Dose)
    opt = optimize_drink_timing(
        intakes=intakes,
        profile=profile,
        candidate_dose_mg=80.0,
        candidate_duration_minutes=15.0,
        reference_time=ref,
        bedtime=bedtime,
        sleep_target_mg=40.0,
        peak_margin_mg=0.5,
    )

    peak_opt = opt["peak_optimization"]
    assert peak_opt["feasible"] is True
    assert peak_opt["earliest_time_iso"] is not None
    assert peak_opt["wait_minutes"] > 0
    # Verifikation: zum empfohlenen Zeitpunkt liegt der neue Peak unter dem bisherigen Peak
    assert peak_opt["projected_peak_mg"] <= peak_opt["existing_peak_mg"] - 0.5 + 0.05

    sleep_opt = opt["sleep_optimization"]
    assert sleep_opt["feasible_at_reference"] is True
    assert sleep_opt["latest_time_iso"] is not None

    # Prüfe, dass ein Start zum berechneten spätesten Zeitpunkt <= 40 mg zur Schlafenszeit liefert
    ka = profile["absorption_ka_per_h"]
    ke = profile["ke_per_h"]
    total_at_bed = evaluate_total_caffeine(
        bedtime,
        [
            *intakes,
            {
                "start_time_iso": sleep_opt["latest_time_iso"],
                "duration_minutes": 15.0,
                "caffeine_mg": 80.0,
            },
        ],
        ka,
        ke,
    )
    assert total_at_bed <= 40.2


def test_optimizer_rejects_late_bedtime_absorption_trick_and_exceeding_peak() -> None:
    profile = _sample_profile()
    intakes = [
        {
            "product_name": "Espresso",
            "start_time_iso": "2026-11-14T08:00:00",
            "duration_minutes": 0.0,
            "caffeine_mg": 63.0,
        }
    ]
    # 22:50 Uhr -> 10 Min vor 23:00 Schlafenszeit noch 200 mg Koffeintablette
    ref = datetime(2026, 11, 14, 22, 50, 0)
    bedtime = datetime(2026, 11, 14, 23, 0, 0)

    opt = optimize_drink_timing(
        intakes=intakes,
        profile=profile,
        candidate_dose_mg=200.0,
        candidate_duration_minutes=0.0,
        reference_time=ref,
        bedtime=bedtime,
        sleep_target_mg=40.0,
    )

    # 200 mg allein übersteigt den 63-mg-Espresso-Peak
    assert opt["peak_optimization"]["feasible"] is False
    assert opt["peak_optimization"]["status"] == "exceeds_peak_alone"
    assert 0.0 < opt["peak_optimization"]["max_allowed_percent"] < 40.0

    # 10 Min vor Schlafenszeit darf 200 mg NICHT als "feasible" durchgehen (Peak käme im Schlaf!)
    assert opt["sleep_optimization"]["feasible_at_reference"] is False
    assert opt["sleep_optimization"]["status"] == "too_late_for_bedtime"
    assert opt["sleep_optimization"]["falls_below_target_time_iso"] is not None


def test_daily_dose_summary_calculation() -> None:
    profile = {**_sample_profile(), "max_daily_dose_mg": 300.0}
    intakes = [
        # Vortag darf nicht in die heutige Tagesdosis zählen
        {
            "product_name": "Vortags-Kaffee",
            "start_time_iso": "2026-11-13T21:00:00",
            "duration_minutes": 10.0,
            "caffeine_mg": 100.0,
        },
        {
            "product_name": "Filterkaffee",
            "start_time_iso": "2026-11-14T08:30:00",
            "duration_minutes": 10.0,
            "caffeine_mg": 120.0,
        },
        {
            "product_name": "Koffeintablette",
            "start_time_iso": "2026-11-14T14:00:00",
            "duration_minutes": 0.0,
            "caffeine_mg": 200.0,
        },
    ]
    series = generate_pk_series(
        intakes=intakes,
        profile=profile,
        reference_time=datetime(2026, 11, 14, 15, 0, 0),
    )
    summary = series["summary"]
    assert summary["daily_total_dose_mg"] == 320.0
    assert summary["max_daily_dose_mg"] == 300.0
    assert summary["remaining_daily_dose_mg"] == -20.0
    assert abs(summary["daily_dose_percent"] - 106.7) < 0.2
    assert summary["daily_dose_exceeded"] is True


def test_long_history_intakes_do_not_expand_plot_window_or_peak() -> None:
    profile = _sample_profile()
    intakes = [
        # 60 Tage alte sehr hohe Einnahme darf Plot-Start und heutigen Tages-Peak nicht verzerren
        {
            "product_name": "Historischer Doppel-Monster",
            "start_time_iso": "2026-09-15T09:00:00",
            "duration_minutes": 10.0,
            "caffeine_mg": 400.0,
        },
        # Späte Einnahme vom Vorabend (im Lookback) trägt um 00:00 noch messbar bei
        {
            "product_name": "Später Espresso",
            "start_time_iso": "2026-11-13T22:30:00",
            "duration_minutes": 0.0,
            "caffeine_mg": 63.0,
        },
        # Heutige Einnahme
        {
            "product_name": "Filterkaffee",
            "start_time_iso": "2026-11-14T09:00:00",
            "duration_minutes": 15.0,
            "caffeine_mg": 100.0,
        },
    ]
    ref = datetime(2026, 11, 14, 11, 0, 0)
    series = generate_pk_series(intakes=intakes, profile=profile, reference_time=ref)

    assert series["window_start_iso"] == "2026-11-14T00:00:00"
    assert len(series["timestamps"]) < 500
    # Vorabend-Espresso wirkt um 00:00 Uhr noch nach (> 20 mg)
    assert series["active_mg"][0] > 20.0
    # Heutiger Peak stammt nicht von den 400 mg vor 60 Tagen
    assert series["summary"]["daily_peak_mg"] < 150.0


