"""v0.4 : bilan de la semaine d'observation de la chaîne quotidienne (ADR 0006).

    uv run python scripts/pipeline/observation_summary.py --jusqu-au 2026-11-30

Lit sur l'API publique de GitHub, sans jeton : les fichiers de prévision et d'absence de la
branche `donnees/previsions`, et les exécutions des workflows depuis le 25/11/2026. Écrit
`docs/v0.4-chaine/data/observation.json`. Environ 15 appels, sous la limite de 60 appels par
heure sans jeton ; arrêt au premier refus. Ne lit aucune consommation.
"""

from __future__ import annotations

import argparse
import base64
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

API = "https://api.github.com/repos/mangnathan/day-ahead-load"
BRANCH = "donnees/previsions"
FIRST_DAY = "2026-11-25"
OUTPUT = Path("docs/v0.4-chaine/data/observation.json")
PARIS = ZoneInfo("Europe/Paris")
# Heures planifiées (UTC) des workflows, dans l'ordre des départs d'une même journée.
SCHEDULES = {"Prévision quotidienne": ["08:20", "09:15"], "Disponibilité ECMWF": ["09:00"]}


def get(path: str) -> Any:
    request = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - hôte fixe
        return json.load(response)


def instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def deadline(day: date) -> datetime:
    """Midi, heure de Paris, la veille du jour livré."""
    return datetime(day.year, day.month, day.day, 12, tzinfo=PARIS) - timedelta(days=1)


def forecasts(last: date) -> list[dict[str, Any]]:
    rows = []
    for entry in sorted(get(f"/contents/previsions?ref={BRANCH}"), key=lambda e: e["name"]):
        day = date.fromisoformat(entry["name"][:-5])
        if day - timedelta(days=1) > last:  # décision prise après la fin de l'observation
            continue
        body = get(f"/contents/previsions/{entry['name']}?ref={BRANCH}")
        record = json.loads(base64.b64decode(body["content"]))
        run = record["execution"]
        start = instant(run["depart_de_l_execution_utc"])
        end = instant(run["fin_de_l_etape_de_prevision_utc"])
        rows.append(
            {
                "jour_livre": str(day),
                "execution": run["workflow_run_id"],
                "depart_utc": run["depart_de_l_execution_utc"],
                "fin_prevision_utc": run["fin_de_l_etape_de_prevision_utc"],
                "duree_prevision_s": round((end - start).total_seconds()),
                "marge_avant_midi_min": round((deadline(day) - end).total_seconds() / 60),
                "statut": run["statut"],
                "calcul_de_secours": run["calcul_de_secours_pour_la_veille"],
                "demi_heures": len(record["contenu"]["demi_heures"]),
            }
        )
    return rows


def absences() -> list[str]:
    try:
        return [entry["name"] for entry in get(f"/contents/absences?ref={BRANCH}")]
    except urllib.error.HTTPError as error:
        if error.code == 404:  # aucun dossier d'absences : aucune absence
            return []
        raise


def scheduled_delays(last: date) -> dict[str, list[dict[str, Any]]]:
    runs = get(f"/actions/runs?per_page=100&created=>={FIRST_DAY}")["workflow_runs"]
    out: dict[str, list[dict[str, Any]]] = {name: [] for name in SCHEDULES}
    by_day: dict[tuple[str, date], list[datetime]] = {}
    for run in runs:
        if run["event"] != "schedule" or run["name"] not in SCHEDULES:
            continue
        start = instant(run["run_started_at"])
        if start.date() <= last:
            by_day.setdefault((run["name"], start.date()), []).append(start)
    for (name, day), starts in sorted(by_day.items()):
        for planned, start in zip(SCHEDULES[name], sorted(starts), strict=False):
            hour, minute = (int(part) for part in planned.split(":"))
            planned_at = start.replace(hour=hour, minute=minute, second=0)
            out[name].append(
                {
                    "jour": str(day),
                    "prevu_utc": planned,
                    "depart_utc": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "retard_h": round((start - planned_at).total_seconds() / 3600, 1),
                }
            )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jusqu-au", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    rows = forecasts(args.jusqu_au)
    delays = scheduled_delays(args.jusqu_au)
    body = {
        "periode": {"premier_jour": FIRST_DAY, "dernier_jour": str(args.jusqu_au)},
        "source": "API publique de GitHub : branche donnees/previsions et exécutions",
        "previsions": rows,
        "absences": absences(),
        "a_l_heure": sum(row["statut"] == "à l'heure" for row in rows),
        "departs_planifies": delays,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    on_time, missing = body["a_l_heure"], len(body["absences"])
    print(f"{len(rows)} prévisions, {on_time} à l'heure, {missing} absences")


if __name__ == "__main__":
    main()
