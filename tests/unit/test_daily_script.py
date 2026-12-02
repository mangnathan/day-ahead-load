from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

from day_ahead_load import daily
from day_ahead_load import modelling as md

DAY = date(2026, 11, 26)
NOW = datetime(2026, 11, 25, 8, 20, tzinfo=UTC)
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "pipeline" / "daily_forecast.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("daily_forecast", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def national_run(run_day: date) -> pd.DataFrame:
    hours = pd.date_range(pd.Timestamp(run_day, tz="UTC"), periods=72, freq="h")
    return pd.DataFrame(
        {
            "temperature_2m": 8.0 + 0.1 * hours.hour.to_numpy(dtype=float),
            "cloud_cover": 50.0,
            "wind_speed_10m": 5.0,
            "shortwave_radiation": 100.0,
        },
        index=hours,
    )


@pytest.fixture
def script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[ModuleType, Path, list[date]]:
    module = load_script()
    fetched: list[date] = []
    rng = np.random.default_rng(0)
    x = pd.DataFrame({name: rng.normal(size=1_000) for name in md.FEATURES})
    model = str(md.fit(x, pd.Series(50_000.0 + 1_000.0 * x["temperature_2m"])).model_to_string())
    offsets = {
        str(s): {"0.025": -2e3, "0.1": -1e3, "0.5": 0.0, "0.9": 1e3, "0.975": 2e3, "0.4616": -50.0}
        for s in range(48)
    }

    def fake_fetch(run_day: date, downloader: object, deadline: float) -> pd.DataFrame:
        fetched.append(run_day)
        return national_run(run_day)

    clock = [NOW]

    def fake_pause(seconds: float) -> None:  # l'horloge avance, rien n'attend vraiment
        clock[0] += timedelta(seconds=seconds)

    monkeypatch.setattr(module.daily, "now_utc", lambda: clock[0])
    monkeypatch.setattr(module, "pause", fake_pause)
    monkeypatch.setattr(module, "CLOCK", clock, raising=False)
    monkeypatch.setattr(module, "fetch_run", fake_fetch)
    monkeypatch.setattr(module, "load_artefacts", lambda: (model, offsets, {"modele_sha256": "x"}))
    level = tmp_path / "niveau" / "2026-11.json"
    level.parent.mkdir(parents=True)
    level.write_text(json.dumps({"niveaux": {str(DAY): 52_000.0}}), encoding="utf-8")
    return module, tmp_path, fetched


def run(module: ModuleType, root: Path, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(sys, "argv", ["daily_forecast", "--donnees", str(root)])
    return int(module.main())


def test_a_start_more_than_four_hours_before_the_limit_stops_without_any_call(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, fetched = script
    module.CLOCK[0] = datetime(2026, 11, 25, 6, 29, tzinfo=UTC)  # limite : 10 h 30 UTC
    calls: list[date] = []
    monkeypatch.setattr(module, "deposit_time", lambda d: calls.append(d))
    assert run(module, root, monkeypatch) == 0
    assert not (root / "previsions" / f"{DAY}.json").exists()
    assert fetched == [] and calls == []


def test_a_start_waits_for_the_weather_of_the_day_then_computes_without_fallback(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, _ = script
    module.CLOCK[0] = datetime(2026, 11, 25, 7, 0, tzinfo=UTC)
    deposit = datetime(2026, 11, 25, 6, 0, tzinfo=UTC)  # utilisable à 8 h UTC
    monkeypatch.setattr(module, "deposit_time", lambda d: deposit)
    assert run(module, root, monkeypatch) == 0
    record = json.loads((root / "previsions" / f"{DAY}.json").read_text(encoding="utf-8"))
    assert record["execution"]["calcul_de_secours_pour_la_veille"] is False
    assert record["execution"]["attente_de_la_meteo_min"] == 60


def test_the_fallback_is_used_only_at_the_limit_30_minutes_before_noon(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, fetched = script
    module.CLOCK[0] = datetime(2026, 11, 25, 9, 55, tzinfo=UTC)
    monkeypatch.setattr(module, "deposit_time", lambda d: None)
    assert run(module, root, monkeypatch) == 0
    assert module.CLOCK[0] == datetime(2026, 11, 25, 10, 30, tzinfo=UTC)
    record = json.loads((root / "previsions" / f"{DAY}.json").read_text(encoding="utf-8"))
    assert record["execution"]["calcul_de_secours_pour_la_veille"] is True
    assert record["execution"]["attente_de_la_meteo_min"] == 35
    assert DAY - timedelta(days=1) not in fetched
    assert record["contenu_sha256"] == daily.content_sha256(record["contenu"])


def test_a_scheduled_start_records_its_schedule_and_a_manual_one_says_so(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, _, _ = script
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("PROGRAMMATION", "37 8 * * *")
    assert module.trigger() == {"depart": "programmé", "programmation": "37 8 * * *"}
    monkeypatch.setenv("PROGRAMMATION", "37 8 * * * ; rm -rf /")
    assert module.trigger() == {"depart": "manuel"}
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    assert module.trigger() == {"depart": "manuel"}


def test_a_ready_run_gives_one_forecast_that_a_second_run_never_overwrites(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, fetched = script
    monkeypatch.setattr(module, "deposit_time", lambda d: NOW - timedelta(hours=3))
    assert run(module, root, monkeypatch) == 0
    path = root / "previsions" / f"{DAY}.json"
    first = path.read_bytes()
    assert sorted(fetched) == [DAY - timedelta(days=k) for k in range(4, 0, -1)]
    assert run(module, root, monkeypatch) == 0
    assert path.read_bytes() == first
    content = json.loads(first)["contenu"]
    assert len(content["demi_heures"]) == 48
    assert "pas des données RTE" in content["etiquettes"][0]


def test_a_missing_level_gives_an_absence_and_a_failure(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, _ = script
    (root / "niveau" / "2026-11.json").unlink()
    monkeypatch.setattr(module, "deposit_time", lambda d: NOW - timedelta(hours=3))
    assert run(module, root, monkeypatch) == 1
    absence = json.loads((root / "absences" / f"{DAY}.json").read_text(encoding="utf-8"))
    assert "niveau" in absence["cause"]
    assert not (root / "previsions" / f"{DAY}.json").exists()


def test_an_exhausted_time_budget_gives_an_absence_not_a_hang(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, _ = script

    def slow_fetch(run_day: date, downloader: object, deadline: float) -> pd.DataFrame:
        if run_day < DAY - timedelta(days=1):
            raise module.TimeBudgetExceededError("budget de temps épuisé")
        return national_run(run_day)

    monkeypatch.setattr(module, "fetch_run", slow_fetch)
    monkeypatch.setattr(module, "deposit_time", lambda d: NOW - timedelta(hours=3))
    assert run(module, root, monkeypatch) == 1
    absence = json.loads((root / "absences" / f"{DAY}.json").read_text(encoding="utf-8"))
    assert "temperature_lissee_72h" in absence["cause"]
    assert (root / "meteo" / f"run-{DAY - timedelta(days=1)}.csv").exists()


def test_the_forecast_publishes_the_rule_of_its_level(
    script: tuple[ModuleType, Path, list[date]], monkeypatch: pytest.MonkeyPatch
) -> None:
    module, root, _ = script
    monkeypatch.setattr(module, "deposit_time", lambda d: NOW - timedelta(hours=3))
    assert run(module, root, monkeypatch) == 0
    content = json.loads((root / "previsions" / f"{DAY}.json").read_text(encoding="utf-8"))
    assert content["contenu"]["regle_du_niveau"] == daily.LEVEL_RULE_M3  # fichier sans règles

    level = root / "niveau" / "2026-11.json"
    level.write_text(
        json.dumps({"niveaux": {str(DAY): 52_000.0}, "regles": {str(DAY): "repli : test"}}),
        encoding="utf-8",
    )
    assert module.load_level(root / "niveau", DAY) == (52_000.0, "repli : test")


def test_the_daily_script_uses_short_delays() -> None:
    module = load_script()
    assert module.FETCH_TIMEOUT_S <= 20 and module.RETRY_WAIT_S <= 30
    assert module.TIME_BUDGET_S <= 600
