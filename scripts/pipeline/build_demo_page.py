"""v0.5 : construit la page de démonstration (journal des choix, entrée 30).

    uv run python scripts/pipeline/build_demo_page.py --donnees donnees --sortie site

`--donnees` est une copie de la branche `donnees/previsions`. Lit les prévisions et absences
publiées et les erreurs de la validation (v0.2), puis écrit le site fixe dans `--sortie`.
Aucun appel réseau, aucune série de RTE, aucune donnée de la période de test.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from day_ahead_load import demo_page

VALIDATION = Path("docs/v0.2-incertitude/data/intervalles.json")


def read_all(folder: Path) -> list[dict[str, Any]]:
    if not folder.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def validation() -> demo_page.Validation:
    official = json.loads(VALIDATION.read_text(encoding="utf-8"))["procedure_mensuelle"]
    gaps = official["ecart_aux_references_echantillon_du_bilan"]
    return demo_page.Validation(
        model=float(official["rapport_au_naif_j7"]["procedure_mensuelle"]["mape_pct"]),
        naive_week=float(gaps["naif_j7"]["mape_reference_pct"]),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donnees", type=Path, required=True)
    parser.add_argument("--sortie", type=Path, required=True)
    args = parser.parse_args()
    forecasts = read_all(args.donnees / "previsions")
    absences = read_all(args.donnees / "absences")
    # Le tableau mensuel en conditions réelles reste vide tant que l'évaluation prospective
    # n'a mesuré aucun mois complet (entrée 30).
    files = demo_page.site(forecasts, absences, validation(), months=[])
    args.sortie.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (args.sortie / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"page écrite : {len(forecasts)} prévisions, {len(absences)} absences")


if __name__ == "__main__":
    main()
