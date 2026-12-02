"""Prévision du lendemain, avant midi la veille (journal des choix, entrées 27 et 33).

Lancé par le workflow « Prévision quotidienne », à chaque départ programmé (un par heure) ou
à la main :

    uv run python scripts/pipeline/daily_forecast.py --donnees donnees

`--donnees` est la copie locale de la branche `donnees/previsions`. Le script :

1. ne fait rien si la prévision ou l'absence du lendemain existe déjà (une seule par jour) ;
2. calcule si le calcul de 00 UTC de la veille est utilisable (dépôt sur la copie AWS
   d'Open-Meteo plus 2 h, et calcul servi par l'API) ; sinon, s'arrête sans rien écrire s'il
   reste plus de 4 heures avant la limite (30 minutes avant midi, heure de Paris), attend
   jusqu'à la limite en vérifiant toutes les 10 minutes, et applique le calcul de secours à la
   limite seulement (entrée 33, complément du 02/12/2026) ;
3. complète les calculs des quatre jours précédents s'ils manquent ;
4. écrit la prévision, ou une absence motivée si une entrée manque, et affiche l'empreinte
   sha256 du contenu dans le journal de l'exécution.

Le statut « à l'heure » ou « en retard » est ajouté ensuite par `stamp_forecast.py`, à partir
des heures enregistrées par GitHub.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from day_ahead_load import availability as av
from day_ahead_load import daily, frozen
from day_ahead_load import temperature_index as ti
from day_ahead_load import weather as w
from day_ahead_load import weather_features as wf
from day_ahead_load.weather_points import POINTS

ARTEFACTS = Path("artefacts/v0.4")
CONTROL = Path("docs/v0.0-faisabilite/data/meteo-controle.json")
WEIGHTS = Path("docs/v0.0-faisabilite/data/indice-temperature-poids.json")
DAILY_CAP = 100
# Délais courts pour tenir midi : les machines de GitHub ont des coupures intermittentes vers
# l'API d'Open-Meteo (constaté en v0.0 et le 25/11/2026). Au-delà du budget de temps, la chaîne
# cesse de télécharger et écrit une absence motivée plutôt que d'être tuée sans trace.
FETCH_TIMEOUT_S = 20.0
RETRY_WAIT_S = 30.0
TIME_BUDGET_S = 600.0
MIN_SERVED_HOURS = 48  # un calcul servi a au moins 48 heures de température
POLL_INTERVAL_S = 600.0  # contrôle de la météo du jour toutes les 10 minutes
# Départs programmés : « 37 H * * * » (entrée 33) ; toute autre valeur est ignorée.
SCHEDULE_FORMAT = re.compile(r"^[0-9]{1,2} [0-9]{1,2} \* \* \*$")


def output(name: str, value: str) -> None:
    """Sortie d'étape pour GitHub Actions, sans effet hors d'un workflow."""
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as out:
            out.write(f"{name}={value}\n")


def elevations() -> dict[str, float]:
    summary = json.loads(CONTROL.read_text(encoding="utf-8"))
    return {entry["commune"]: float(entry["altitude_m"]) for entry in summary["points"]}


class TimeBudgetExceededError(RuntimeError):
    """Le budget de temps des téléchargements est épuisé."""


def fetch_run(run_day: date, downloader: w.Downloader, deadline: float) -> pd.DataFrame:
    """Indice national horaire du calcul de 00 UTC de `run_day`, aux 12 points.

    S'arrête avant un nouvel appel si l'heure limite `deadline` (horloge monotone) est passée.
    """
    source = w.SOURCES["ecmwf_00utc"]
    heights = elevations()
    weights = ti.normalize(
        json.loads(WEIGHTS.read_text(encoding="utf-8"))["resultats"]["consommation"][
            "poids_sur_2016_2023"
        ]
    )
    by_point = {}
    for point in POINTS:
        params = {
            "latitude": f"{point.latitude}",
            "longitude": f"{point.longitude}",
            "elevation": f"{heights[point.commune]}",
            "hourly": ",".join(w.VARIABLES),
            "models": source.model,
            "timezone": "GMT",
            "cell_selection": "land",
            "run": f"{run_day}T00:00",
            "forecast_days": f"{w.RUN_FORECAST_DAYS}",
        }
        request = w.Request(
            "ecmwf_00utc", point, run_day, run_day, w.checked_url(source.url, params)
        )
        if time.monotonic() > deadline:
            raise TimeBudgetExceededError(f"budget de temps épuisé pendant le calcul du {run_day}")
        record = downloader.get(request)
        by_point[point] = w.hourly_frame(record["reponse"]).astype(float)
    return wf.national(by_point, weights)


def deposit_time(run_day: date) -> datetime | None:
    """Heure de dépôt du calcul de 00 UTC sur la copie AWS d'Open-Meteo, ou None."""
    fetched = av.fetch_once_retry(av.AWS_RUN_URL.format(day=run_day), av.urllib_fetch, sleep=_sleep)
    if fetched.status != "ok":
        return None
    created = json.loads(fetched.body).get("created_at")
    return pd.Timestamp(created).tz_convert("UTC").to_pydatetime() if created else None


def _sleep(seconds: float) -> None:
    time.sleep(min(seconds, RETRY_WAIT_S))


def pause(seconds: float) -> None:
    """Attente entre deux contrôles de la météo du jour ; remplacée dans les tests."""
    time.sleep(seconds)


def fetch_ready_run(run_day: date, downloader: w.Downloader, now: datetime) -> pd.DataFrame | None:
    """Le calcul de 00 UTC de `run_day` s'il est utilisable et servi, sinon None."""
    deposit = deposit_time(run_day)
    if deposit is None or not daily.run_ready(now, deposit):
        return None
    try:
        frame = fetch_run(run_day, downloader, time.monotonic() + TIME_BUDGET_S)
    except (TimeBudgetExceededError, w.NetworkInterruptedError) as error:
        print(f"calcul du {run_day} non téléchargé : {error}")
        return None
    if int(frame["temperature_2m"].notna().sum()) < MIN_SERVED_HOURS:
        return None
    return frame


def trigger() -> dict[str, Any]:
    """Comment le départ a été lancé, et son retard s'il était programmé (entrée 33)."""
    schedule = os.environ.get("PROGRAMMATION", "")
    if os.environ.get("GITHUB_EVENT_NAME") != "schedule" or not SCHEDULE_FORMAT.match(schedule):
        return {"depart": "manuel"}
    return {"depart": "programmé", "programmation": schedule}


def load_runs(folder: Path, days: list[date]) -> dict[date, pd.DataFrame]:
    runs = {}
    for d in days:
        path = folder / f"run-{d}.csv"
        if path.exists():
            runs[d] = daily.run_from_csv(path.read_text(encoding="utf-8"))
    return runs


def load_level(folder: Path, day: date) -> tuple[float | None, str | None]:
    """Niveau du jour livré et la règle qui l'a donné ; les fichiers antérieurs à l'entrée 29
    n'ont pas de champ « regles » : leurs niveaux viennent tous de la règle M+3."""
    month = (day - timedelta(days=1)).strftime("%Y-%m")
    path = folder / f"{month}.json"
    if not path.exists():
        return None, None
    body = json.loads(path.read_text(encoding="utf-8"))
    value = body["niveaux"].get(str(day))
    if value is None:
        return None, None
    return float(value), body.get("regles", {}).get(str(day), daily.LEVEL_RULE_M3)


def load_artefacts() -> tuple[str, dict[str, dict[str, float]], dict[str, Any]]:
    meta = json.loads((ARTEFACTS / "meta.json").read_text(encoding="utf-8"))
    model_bytes = (ARTEFACTS / meta["modele"]["fichier"]).read_bytes()
    offsets_bytes = (ARTEFACTS / meta["fourchette"]["fichier"]).read_bytes()
    if frozen.sha256(model_bytes) != meta["modele"]["sha256"]:
        raise RuntimeError("le modèle figé ne correspond pas à son empreinte")
    if frozen.sha256(offsets_bytes) != meta["fourchette"]["sha256"]:
        raise RuntimeError("la fourchette figée ne correspond pas à son empreinte")
    summary = {
        "modele_sha256": meta["modele"]["sha256"],
        "configuration_sha256": meta["modele"]["configuration_sha256"],
        "fourchette_sha256": meta["fourchette"]["sha256"],
        "commit_des_artefacts": meta["commit"],
    }
    return model_bytes.decode("utf-8"), json.loads(offsets_bytes), summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donnees", type=Path, required=True)
    args = parser.parse_args()
    root: Path = args.donnees

    now = daily.now_utc()
    day = daily.delivered_day(now)
    run_day = day - timedelta(days=1)
    target = root / "previsions" / f"{day}.json"
    output("jour", str(day))
    if target.exists() or (root / "absences" / f"{day}.json").exists():
        print(f"{day} : déjà traité, rien à écrire")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        budget = w.Budget(Path(tmp) / "journal.json", Path(tmp) / "ARRET.json", cap=DAILY_CAP)
        downloader = w.Downloader(
            Path(tmp) / "cache",
            budget,
            fetch=lambda url: w.urllib_fetch(url, timeout=FETCH_TIMEOUT_S),
            retry_wait=RETRY_WAIT_S,
        )
        meteo = root / "meteo"
        secours = False
        waited_s = 0.0
        # Calcul de la veille : seulement s'il est déposé depuis 2 h et servi par l'API.
        if not (meteo / f"run-{run_day}.csv").exists():
            if daily.waiting_decision(now, day) == "arreter":
                print(f"{day} : trop tôt pour attendre la météo, un départ suivant calculera")
                return 0
            while True:
                frame = fetch_ready_run(run_day, downloader, daily.now_utc())
                if frame is not None:
                    daily.write_once(meteo / f"run-{run_day}.csv", daily.run_to_csv(frame))
                    break
                if daily.waiting_decision(daily.now_utc(), day) == "secours":
                    secours = True
                    print(f"calcul du {run_day} indisponible à la limite : calcul de secours")
                    break
                # La dernière attente s'arrête à la limite, pas 10 minutes plus tard.
                left = (daily.fallback_limit(day) - pd.Timestamp(daily.now_utc())).total_seconds()
                wait = min(POLL_INTERVAL_S, max(left, 1.0))
                print(f"calcul du {run_day} pas encore utilisable : nouvel essai dans {wait:.0f} s")
                pause(wait)
                waited_s += wait
        deadline = time.monotonic() + TIME_BUDGET_S
        # Calculs plus anciens, publiés depuis longtemps : complétés s'ils manquent.
        # Une coupure ou le budget de temps épuisé arrête les téléchargements : il manquera
        # alors une entrée, et la chaîne écrira une absence motivée.
        for k in range(2, daily.RUN_DAYS_BACK + 1):
            older = day - timedelta(days=k)
            if (meteo / f"run-{older}.csv").exists():
                continue
            try:
                frame = fetch_run(older, downloader, deadline)
            except (TimeBudgetExceededError, w.NetworkInterruptedError) as error:
                print(f"calcul du {older} non téléchargé : {error}")
                break
            daily.write_once(meteo / f"run-{older}.csv", daily.run_to_csv(frame))
        print(f"{downloader.calls} appels à Open-Meteo")

    days = [day - timedelta(days=k) for k in range(daily.RUN_DAYS_BACK, 0, -1)]
    level, level_rule = load_level(root / "niveau", day)
    inputs = daily.Inputs(day, daily.runs_frame(load_runs(meteo, days)), level, level_rule)
    model_text, offsets, artefacts = load_artefacts()
    result = daily.forecast(inputs, model_text, offsets)
    execution = {
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID"),
        **trigger(),
        "attente_de_la_meteo_min": round(waited_s / 60),
        "calcul_de_secours_pour_la_veille": secours,
    }
    if isinstance(result, daily.Absence):
        body = {"jour_livre": str(day), "cause": result.cause, "execution": execution}
        daily.write_once(
            root / "absences" / f"{day}.json", json.dumps(body, indent=2, ensure_ascii=False) + "\n"
        )
        print(f"{day} : pas de prévision, {result.cause}")
        output("absence", "true")
        return 1
    content = daily.core(day, result, inputs, artefacts)
    digest = daily.content_sha256(content)
    record = {"contenu": content, "contenu_sha256": digest, "execution": execution}
    daily.write_once(target, json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    print(f"{day} : prévision écrite, empreinte sha256 du contenu {digest}")
    output("fichier", str(target))
    output("empreinte", digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
