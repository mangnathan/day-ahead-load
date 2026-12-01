"""v1.1 : preuve durable de l'heure des fichiers publiés (journal des choix, entrée 32).

    uv run python scripts/pipeline/prove.py empreinte --donnees donnees --jour AAAA-MM-JJ
    uv run python scripts/pipeline/prove.py ancrer --donnees donnees [--jour AAAA-MM-JJ]

`empreinte` donne le chemin du fichier publié pour le jour livré (prévision ou absence) et
l'empreinte sha256 de ses octets, pour l'étape qui crée la publication GitHub verrouillée.

`ancrer` envoie cette empreinte aux calendriers d'OpenTimestamps et écrit le fichier de preuve
`preuves/AAAA-MM-JJ.json.ots`, puis complète les preuves des jours précédents qui attendent
encore leur bloc Bitcoin. Au plus 10 appels aux calendriers par exécution. Aucun jeton.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

from opentimestamps.calendar import RemoteCalendar

from day_ahead_load import proof

TIMEOUT_S = 20.0
USER_AGENT = "day-ahead-load"


def output(name: str, value: str) -> None:
    """Sortie d'étape pour GitHub Actions, sans effet hors d'un workflow."""
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as out:
            out.write(f"{name}={value}\n")


def day_or_empty(value: str) -> str:
    """Un jour au format AAAA-MM-JJ, ou rien : la valeur sert dans des noms de fichiers."""
    return date.fromisoformat(value).isoformat() if value else ""


def published_file(root: Path, day: str) -> Path:
    """Le fichier publié pour le jour livré : sa prévision ou son absence, jamais les deux."""
    candidates = (root / "previsions" / f"{day}.json", root / "absences" / f"{day}.json")
    existing = [p for p in candidates if p.exists()]
    if len(existing) != 1:
        raise proof.ProofError(f"{day} : {len(existing)} fichier(s) publié(s), 1 attendu")
    return existing[0]


def submit(url: str, message: bytes) -> Any:
    return RemoteCalendar(url, user_agent=USER_AGENT).submit(message, timeout=TIMEOUT_S)


def fetch(url: str, commitment: bytes) -> Any:
    return RemoteCalendar(url, user_agent=USER_AGENT).get_timestamp(commitment, timeout=TIMEOUT_S)


def fingerprint(root: Path, day: str) -> None:
    path = published_file(root, day)
    digest = proof.sha256_hex(path.read_bytes())
    print(f"{day} : {path.relative_to(root).as_posix()}, empreinte sha256 {digest}")
    output("chemin", path.relative_to(root).as_posix())
    output("empreinte", digest)


def anchor(root: Path, day: str | None) -> int:
    folder = root / "preuves"
    folder.mkdir(exist_ok=True)
    budget = proof.CallBudget()
    status = 0
    if day:
        target = folder / f"{day}.json.ots"
        if target.exists():
            print(f"{day} : preuve OpenTimestamps déjà écrite")
        else:
            try:
                data = published_file(root, day).read_bytes()
                target.write_bytes(proof.stamp(data, submit, budget, os.urandom(16)))
                print(f"{day} : empreinte envoyée aux calendriers, preuve incomplète écrite")
            except proof.ProofError as error:
                print(f"{day} : preuve manquante, {error}")
                status = 1
    for path in sorted(folder.glob("*.json.ots")):
        try:
            upgraded, changed = proof.upgrade(path.read_bytes(), fetch, budget)
        except proof.BudgetExhaustedError:
            print("plafond d'appels atteint : les autres preuves seront complétées plus tard")
            break
        if changed:
            path.write_bytes(upgraded)
            print(f"{path.name} : preuve complétée par les calendriers")
    print(f"{budget.calls} appels aux calendriers")
    return status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["empreinte", "ancrer"])
    parser.add_argument("--donnees", type=Path, required=True)
    # Vide : seules les preuves des jours précédents sont complétées.
    parser.add_argument("--jour", default="", type=day_or_empty)
    args = parser.parse_args()
    if args.action == "empreinte":
        if not args.jour:
            parser.error("empreinte demande --jour")
        fingerprint(args.donnees, args.jour)
        return 0
    return anchor(args.donnees, args.jour or None)


if __name__ == "__main__":
    sys.exit(main())
