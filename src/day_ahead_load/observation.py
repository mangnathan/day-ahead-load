"""Bilan de la semaine d'observation de la v1.1 (journal des choix, entrées 32 et 33).

Fonctions pures : elles jugent des fichiers publiés, des publications GitHub et des preuves
OpenTimestamps déjà lus par `scripts/pipeline/observation_v1_1.py`, sans appel réseau.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd

from day_ahead_load import daily, proof

# Entrée 32 : preuve OpenTimestamps complète en moins de 48 heures, échec au-delà de 72 heures.
ANCHOR_SUCCESS = timedelta(hours=48)
ANCHOR_FAILURE = timedelta(hours=72)


def instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def day_summary(
    day: date,
    data: bytes,
    folder: str,
    release: dict[str, Any] | None,
    ots: bytes | None,
    anchor_completed: datetime | None,
    now: datetime,
) -> dict[str, Any]:
    """Ce que la semaine d'observation retient d'un jour livré.

    `folder` vaut « previsions » ou « absences » ; `anchor_completed` est l'heure de départ de
    l'exécution qui a complété la preuve OpenTimestamps, si elle l'est ; `now` sert à juger une
    preuve encore incomplète.
    """
    run = json.loads(data).get("execution", {})
    row: dict[str, Any] = {
        "jour_livre": str(day),
        "fichier": f"{folder}/{day}.json",
        "execution": run.get("workflow_run_id"),
        "depart": run.get("depart", "inconnu"),
        "statut": run.get("statut"),
        "calcul_de_secours": run.get("calcul_de_secours_pour_la_veille"),
        "attente_de_la_meteo_min": run.get("attente_de_la_meteo_min"),
    }
    started = run.get("depart_de_l_execution_utc")
    if run.get("programmation") and started:
        row["programmation"] = run["programmation"]
        row["retard_du_depart_h"] = daily.scheduled_delay_hours(
            run["programmation"], instant(started)
        )
    # Entrée 33 : une prévision calculée avant midi par un départ programmé.
    row["demarrage_automatique_reussi"] = (
        folder == "previsions" and row["depart"] == "programmé" and row["statut"] == "à l'heure"
    )
    end = run.get("fin_de_l_etape_de_prevision_utc")
    checks = proof.assess(day, data, release, ots, instant(end) if end else None)
    row["preuves"] = checks
    row["ancrage_complet_apres_h"] = None
    if anchor_completed is not None and end:
        row["ancrage_complet_apres_h"] = round(
            (anchor_completed - instant(end)).total_seconds() / 3600, 1
        )
    row["preuve_reussie"], row["preuve_en_echec"] = _proof_verdict(row, checks, end, now)
    return row


def _proof_verdict(
    row: dict[str, Any], checks: dict[str, Any], end: str | None, now: datetime
) -> tuple[bool, bool]:
    """(réussite, échec) au sens de l'entrée 32 ; ni l'un ni l'autre est possible."""
    locked = checks.get("publication") == "verrouillée"
    same = checks.get("empreinte_identique") is True
    fast = checks.get("depot_dans_les_10_minutes") is True
    hours = row["ancrage_complet_apres_h"]
    complete_in_time = hours is not None and hours < ANCHOR_SUCCESS.total_seconds() / 3600
    pending_too_long = (
        hours is None
        and end is not None
        and pd.Timestamp(now) - pd.Timestamp(instant(end)) > ANCHOR_FAILURE
    )
    late_anchor = hours is not None and hours > ANCHOR_FAILURE.total_seconds() / 3600
    failure = not locked or not same or pending_too_long or late_anchor
    return (locked and same and fast and complete_in_time and not failure), failure


def verdicts(rows: list[dict[str, Any]], missing: list[str], days: int) -> dict[str, str]:
    """Verdicts des entrées 32 et 33 sur la semaine ; « période incomplète » avant 7 jours.

    Un jour sans aucun fichier publié compte comme un échec des deux chantiers.
    """
    if len(rows) + len(missing) < days:
        incomplete = f"période incomplète : {len(rows) + len(missing)} jour(s) sur {days}"
        return {"demarrage_automatique": incomplete, "preuve_durable": incomplete}
    started = sum(row["demarrage_automatique_reussi"] for row in rows)
    if started == days:
        start_verdict = "réussite"
    elif started >= days - 2:
        start_verdict = "insuffisant"
    else:
        start_verdict = "échec"
    if missing or any(row["preuve_en_echec"] for row in rows):
        proof_verdict = "échec"
    elif all(row["preuve_reussie"] for row in rows):
        proof_verdict = "réussite"
    else:
        proof_verdict = "ni réussite ni échec : voir les jours"
    return {
        "demarrage_automatique": f"{start_verdict} ({started} jours sur {days})",
        "preuve_durable": proof_verdict,
    }
