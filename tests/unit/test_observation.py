"""Bilan de la v1.1 (entrées 32 et 33) : jugement d'un jour et verdicts, sans réseau."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from typing import Any

from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
from opentimestamps.core.timestamp import Timestamp

from day_ahead_load import observation, proof

DAY = date(2026, 12, 4)
END = datetime(2026, 12, 3, 8, 40, tzinfo=UTC)  # fin de la prévision, avant 11 h UTC


def record(depart: str = "programmé", statut: str = "à l'heure") -> bytes:
    execution = {
        "workflow_run_id": "1",
        "depart": depart,
        "programmation": "37 14 * * *",
        "depart_de_l_execution_utc": "2026-12-03T08:00:00Z",
        "fin_de_l_etape_de_prevision_utc": "2026-12-03T08:40:00Z",
        "statut": statut,
        "attente_de_la_meteo_min": 30,
        "calcul_de_secours_pour_la_veille": False,
    }
    if depart != "programmé":
        del execution["programmation"]
    return json.dumps({"contenu": {}, "execution": execution}).encode()


def submit(url: str, message: bytes) -> Any:
    answer = Timestamp(message)
    answer.attestations.add(PendingAttestation("https://alice.btc.calendar.opentimestamps.org"))
    return answer


def fetch(uri: str, commitment: bytes) -> Any:
    answer = Timestamp(commitment)
    answer.attestations.add(BitcoinBlockHeaderAttestation(926_000))
    return answer


def complete_proof(data: bytes) -> bytes:
    pending = proof.stamp(data, submit, proof.CallBudget(), bytes(16))
    return proof.upgrade(pending, fetch, proof.CallBudget())[0]


def release(data: bytes, minutes_after_end: int = 3) -> dict[str, Any]:
    uploaded = (END + timedelta(minutes=minutes_after_end)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "immutable": True,
        "assets": [{"digest": f"sha256:{proof.sha256_hex(data)}", "created_at": uploaded}],
    }


def summary(data: bytes, **changes: Any) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "release": release(data),
        "ots": complete_proof(data),
        "anchor_completed": END + timedelta(hours=20),
        "now": END + timedelta(days=3),
    }
    arguments.update(changes)
    return observation.day_summary(DAY, data, "previsions", **arguments)


def test_a_good_day_succeeds_on_both_counts_and_reads_the_delay_of_its_start() -> None:
    row = summary(record())
    assert row["demarrage_automatique_reussi"] and row["preuve_reussie"]
    assert not row["preuve_en_echec"]
    assert row["retard_du_depart_h"] == 17.38  # prévu à 14 h 37 UTC la veille
    assert row["ancrage_complet_apres_h"] == 20.0


def test_a_manual_or_late_start_is_not_an_automatic_success() -> None:
    assert not summary(record(depart="manuel"))["demarrage_automatique_reussi"]
    assert not summary(record(statut="en retard"))["demarrage_automatique_reussi"]


def test_proof_criteria_follow_entry_32() -> None:
    data = record()
    slow = summary(data, release=release(data, minutes_after_end=11))
    assert not slow["preuve_reussie"] and not slow["preuve_en_echec"]
    assert summary(data, release=None)["preuve_en_echec"]
    pending = proof.stamp(data, submit, proof.CallBudget(), bytes(16))
    waiting = summary(data, ots=pending, anchor_completed=None, now=END + timedelta(hours=60))
    assert not waiting["preuve_reussie"] and not waiting["preuve_en_echec"]
    stuck = summary(data, ots=pending, anchor_completed=None, now=END + timedelta(hours=73))
    assert stuck["preuve_en_echec"]


def test_verdicts_wait_for_seven_days_and_count_a_missing_day_as_a_failure() -> None:
    good = summary(record())
    manual = summary(record(depart="manuel"))
    assert observation.verdicts([good] * 6, [], 7)["preuve_durable"].startswith("période")
    assert observation.verdicts([good] * 7, [], 7) == {
        "demarrage_automatique": "réussite (7 jours sur 7)",
        "preuve_durable": "réussite",
    }
    assert observation.verdicts([good] * 5 + [manual] * 2, [], 7)["demarrage_automatique"] == (
        "insuffisant (5 jours sur 7)"
    )
    with_gap = observation.verdicts([good] * 6, ["2026-12-10"], 7)
    assert with_gap["preuve_durable"] == "échec"
    assert with_gap["demarrage_automatique"] == "insuffisant (6 jours sur 7)"
    assert observation.verdicts([manual] * 7, [], 7)["demarrage_automatique"].startswith("échec")
