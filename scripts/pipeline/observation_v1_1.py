"""v1.1 : bilan de la semaine d'observation (journal des choix, entrées 32 et 33).

    git fetch origin donnees/previsions
    uv run python scripts/pipeline/observation_v1_1.py --depuis 2026-12-05 --jusqu-au 2026-12-11
        --hors-semaine 2026-12-04

Pour chaque jour livré de la période : le départ qui a calculé (programmé ou manuel), son
retard sur l'heure prévue, l'attente de la météo, le statut, puis les deux preuves de l'heure
(publication verrouillée et ancrage OpenTimestamps) et le délai de l'ancrage complet. Compte
aussi les départs programmés arrivés chaque jour. Écrit
`docs/v1.1-chaine/data/observation.json` avec les verdicts des entrées 32 et 33.

Les fichiers et les preuves sont lus dans l'historique Git, octet pour octet ; les publications
et les exécutions sur l'API publique de GitHub, sans jeton : une quinzaine de requêtes, sous la
limite de 60 par heure. Ne lit aucune consommation.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import urllib.request
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from day_ahead_load import observation, proof

API = "https://api.github.com/repos/mangnathan/day-ahead-load"
OUTPUT = Path("docs/v1.1-chaine/data/observation.json")
PARIS = ZoneInfo("Europe/Paris")
DAYS = 7
MAX_PAGES = 10
RUN_ID = re.compile(r"exécution (\d+)$")


def get(path: str) -> Any:
    request = urllib.request.Request(
        API + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "day-ahead-load"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - hôte fixe
        return json.load(response)


def git(*args: str) -> bytes:
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *args]
    return subprocess.run(command, check=True, capture_output=True).stdout  # noqa: S603, S607


def published(ref: str, day: date) -> tuple[str, bytes] | None:
    """Le dossier et les octets du fichier publié pour le jour livré, ou None."""
    for folder in ("previsions", "absences"):
        try:
            return folder, git("show", f"{ref}:{folder}/{day}.json")
        except subprocess.CalledProcessError:
            continue
    return None


def releases() -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for page in range(1, MAX_PAGES + 1):
        batch = get(f"/releases?per_page=100&page={page}")
        for release in batch:
            tag = str(release.get("tag_name", ""))
            if tag.startswith("preuve-"):
                found[tag.removeprefix("preuve-")] = release
        if len(batch) < 100:
            break
    return found


def anchor(ref: str, day: date, data: bytes) -> tuple[bytes | None, datetime | None]:
    """La preuve OpenTimestamps actuelle, et l'heure de départ de l'exécution qui l'a complétée.

    L'heure vient de l'API de GitHub, jamais de la date du commit, qui se règle à la main.
    """
    path = f"preuves/{day}.json.ots"
    try:
        current = git("show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None, None
    log = git("log", "--reverse", "--format=%H%x09%s", ref, "--", path).decode("utf-8")
    for line in log.splitlines():
        commit, subject = line.split("\t", 1)
        if not proof.describe(git("show", f"{commit}:{path}"), data).complete:
            continue
        match = RUN_ID.search(subject)
        if match is None:
            return current, None
        run = get(f"/actions/runs/{match.group(1)}")
        return current, observation.instant(run["run_started_at"])
    return current, None


def arrivals(first: date, last: date) -> dict[str, dict[str, int]]:
    """Départs programmés de la chaîne arrivés chaque jour, heure de Paris, par conclusion."""
    counts: dict[str, Counter[str]] = {}
    since = first - timedelta(days=2)
    for page in range(1, MAX_PAGES + 1):
        batch = get(f"/actions/runs?event=schedule&per_page=100&page={page}&created=>={since}")
        for run in batch["workflow_runs"]:
            if run["name"] != "Prévision quotidienne":
                continue
            local = observation.instant(run["run_started_at"]).astimezone(PARIS).date()
            if since <= local <= last:
                counts.setdefault(str(local), Counter())[str(run["conclusion"])] += 1
        if len(batch["workflow_runs"]) < 100:
            break
    return {day: dict(sorted(c.items())) for day, c in sorted(counts.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/donnees/previsions")
    parser.add_argument("--depuis", type=date.fromisoformat, required=True)
    parser.add_argument("--jusqu-au", type=date.fromisoformat, required=True)
    # Jours publiés dans le bilan mais hors de la semaine jugée (entrée 33, ajout du 03/12/2026).
    parser.add_argument("--hors-semaine", type=date.fromisoformat, nargs="*", default=[])
    args = parser.parse_args()

    now = datetime.now(UTC)
    found = releases()

    def summarise(day: date) -> dict[str, Any] | None:
        entry = published(args.ref, day)
        if entry is None:
            return None
        folder, data = entry
        ots, completed = anchor(args.ref, day, data)
        return observation.day_summary(day, data, folder, found.get(str(day)), ots, completed, now)

    rows, missing = [], []
    day = args.depuis
    while day <= args.jusqu_au:
        row = summarise(day)
        if row is None:
            missing.append(str(day))
        else:
            rows.append(row)
        day += timedelta(days=1)
    outside = [row for row in map(summarise, args.hors_semaine) if row is not None]
    body = {
        "periode": {
            "premier_jour_livre": str(args.depuis),
            "dernier_jour_livre": str(args.jusqu_au),
        },
        "lu_le_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "historique Git de la branche donnees/previsions et API publique de GitHub",
        "jours": rows,
        "jours_sans_fichier": missing,
        "jours_hors_semaine_d_observation": outside,
        "departs_programmes_arrives_par_jour": arrivals(args.depuis, args.jusqu_au),
        # Un jour encore à venir n'est pas un jour manqué : pas de verdict avant la fin.
        "verdicts": (
            observation.verdicts(rows, missing, DAYS)
            if args.jusqu_au < now.date()
            else {
                "demarrage_automatique": "période pas terminée",
                "preuve_durable": "période pas terminée",
            }
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    for row in rows:
        delay = row.get("retard_du_depart_h")
        print(
            f"{row['jour_livre']} : départ {row['depart']}, retard {delay} h,"
            f" {row['statut']}, publication {row['preuves']['publication']},"
            f" ancrage {row['preuves']['ancrage']}"
        )
    print(f"verdicts : {body['verdicts']}")


if __name__ == "__main__":
    main()
