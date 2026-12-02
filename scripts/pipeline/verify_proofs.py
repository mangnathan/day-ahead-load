"""v1.1 : vérifie, sans jeton, les preuves de chaque fichier publié (journal des choix, entrée 32).

    git fetch origin donnees/previsions
    uv run python scripts/pipeline/verify_proofs.py --depuis AAAA-MM-JJ [--sortie fichier.json]

Pour chaque jour livré depuis `--depuis` : la publication `preuve-AAAA-MM-JJ` existe et est
verrouillée, l'empreinte de sa pièce jointe égale celle du fichier publié, son heure de dépôt est
classée (avant midi la veille, avant le jour prévu, ou tardive), et la preuve OpenTimestamps
couvre le fichier et indique son bloc Bitcoin.

Les fichiers sont lus dans l'historique Git, octet pour octet (`--ref`), et les publications sur
l'API publique de GitHub, une requête par centaine de publications. Le contrôle du bloc dans la
chaîne Bitcoin demande un nœud Bitcoin et n'est pas fait ici : la commande `ots verify` de l'outil
officiel le fait, avec le fichier publié et sa preuve.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path
from typing import Any

from day_ahead_load import proof

API = "https://api.github.com/repos/mangnathan/day-ahead-load"
MAX_PAGES = 20


def git(*args: str) -> bytes:
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *args]
    return subprocess.run(command, check=True, capture_output=True).stdout  # noqa: S603, S607


def names(ref: str, folder: str) -> list[str]:
    """Noms des fichiers d'un dossier de la branche de données ; liste vide s'il n'existe pas."""
    try:
        return git("ls-tree", "--name-only", f"{ref}:{folder}").decode("utf-8").split()
    except subprocess.CalledProcessError:
        return []


def files(ref: str, folder: str) -> dict[str, str]:
    """Jour livré -> chemin, pour les fichiers JSON d'un dossier de la branche de données."""
    return {
        n.removesuffix(".json"): f"{folder}/{n}" for n in names(ref, folder) if n.endswith(".json")
    }


def releases() -> dict[str, dict[str, Any]]:
    """Publications `preuve-*` du dépôt, par jour livré."""
    found: dict[str, dict[str, Any]] = {}
    for page in range(1, MAX_PAGES + 1):
        request = urllib.request.Request(
            f"{API}/releases?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "day-ahead-load"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - hôte fixe
            batch = json.load(response)
        for release in batch:
            tag = str(release.get("tag_name", ""))
            if tag.startswith("preuve-"):
                found[tag.removeprefix("preuve-")] = release
        if len(batch) < 100:
            break
    return found


def forecast_end(data: bytes) -> datetime | None:
    end = json.loads(data).get("execution", {}).get("fin_de_l_etape_de_prevision_utc")
    return datetime.fromisoformat(end.replace("Z", "+00:00")) if end else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/donnees/previsions")
    parser.add_argument("--depuis", type=date.fromisoformat, required=True)
    parser.add_argument("--sortie", type=Path)
    args = parser.parse_args()

    published = {**files(args.ref, "absences"), **files(args.ref, "previsions")}
    stamps = {n.removesuffix(".json.ots") for n in names(args.ref, "preuves")}
    found = releases()
    results = []
    for day in sorted(d for d in published if date.fromisoformat(d) >= args.depuis):
        data = git("show", f"{args.ref}:{published[day]}")
        ots = git("show", f"{args.ref}:preuves/{day}.json.ots") if day in stamps else None
        result = proof.assess(
            date.fromisoformat(day), data, found.get(day), ots, forecast_end(data)
        )
        result["fichier"] = published[day]
        results.append(result)
        print(
            f"{day} : publication {result['publication']}"
            + (f", dépôt {result['heure_de_depot']}" if "heure_de_depot" in result else "")
            + f", ancrage {result['ancrage']}"
        )
    if args.sortie:
        args.sortie.write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
    failures = [
        r["jour"] for r in results if not (r["publication_conforme"] and r["ancrage_conforme"])
    ]
    listed = ", ".join(failures) or "aucun"
    print(f"{len(results)} jours vérifiés, {len(failures)} non conformes : {listed}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
