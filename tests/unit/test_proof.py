"""Preuve durable de l'heure (entrée 32) : ancrage, complément, vérification, sans réseau."""

from __future__ import annotations

import importlib.util
from datetime import UTC, date, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from opentimestamps.calendar import CommitmentNotFoundError
from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
from opentimestamps.core.timestamp import Timestamp

from day_ahead_load import proof

DATA = b'{"contenu": {"jour_livre": "2026-12-03"}}\n'
NONCE = bytes(range(16))
DAY = date(2026, 12, 3)  # midi la veille, heure d'hiver : 11 h UTC le 02/12
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "pipeline" / "prove.py"
# Les agrégateurs renvoient l'adresse du calendrier qui gardera l'empreinte.
CALENDAR_OF = {
    proof.CALENDARS[0]: "https://alice.btc.calendar.opentimestamps.org",
    proof.CALENDARS[1]: "https://finney.calendar.eternitywall.com",
    proof.CALENDARS[2]: "https://ots.btc.calendar.catallaxy.com",
}


class FakeCalendars:
    """Calendriers factices : notent chaque appel, répondent comme le vrai protocole."""

    def __init__(self, down: tuple[str, ...] = (), ready: bool = True) -> None:
        self.down, self.ready = down, ready
        self.sent: list[bytes] = []
        self.fetched: list[str] = []

    def submit(self, url: str, message: bytes) -> Any:
        if url in self.down:
            raise OSError("délai dépassé")
        self.sent.append(message)
        answer = Timestamp(message)
        answer.attestations.add(PendingAttestation(CALENDAR_OF[url]))
        return answer

    def fetch(self, uri: str, commitment: bytes) -> Any:
        self.fetched.append(uri)
        if not self.ready:
            raise CommitmentNotFoundError("Pending confirmation in Bitcoin blockchain")
        answer = Timestamp(commitment)
        answer.attestations.add(BitcoinBlockHeaderAttestation(926_000))
        return answer


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("prove", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_new_proof_covers_the_file_and_waits_for_three_calendars() -> None:
    calendars, budget = FakeCalendars(), proof.CallBudget()
    status = proof.describe(proof.stamp(DATA, calendars.submit, budget, NONCE), DATA)
    assert status.digest_matches and not status.complete
    assert status.pending == sorted(CALENDAR_OF.values())
    assert budget.calls == 3


def test_calendars_never_receive_the_file_or_its_bare_digest() -> None:
    calendars = FakeCalendars()
    proof.stamp(DATA, calendars.submit, proof.CallBudget(), NONCE)
    digest = bytes.fromhex(proof.sha256_hex(DATA))
    assert all(message not in (DATA, digest) for message in calendars.sent)


def test_two_answers_are_enough_but_one_is_not() -> None:
    one_down = FakeCalendars(down=(proof.CALENDARS[0],))
    assert proof.stamp(DATA, one_down.submit, proof.CallBudget(), NONCE)
    two_down = FakeCalendars(down=proof.CALENDARS[:2])
    with pytest.raises(proof.ProofError, match="1 calendrier"):
        proof.stamp(DATA, two_down.submit, proof.CallBudget(), NONCE)


def test_the_call_budget_stops_before_going_over_the_cap() -> None:
    budget = proof.CallBudget(cap=2)
    with pytest.raises(proof.BudgetExhaustedError):
        proof.stamp(DATA, FakeCalendars().submit, budget, NONCE)
    assert budget.calls == 2


def test_an_upgrade_completes_the_proof_and_stops_at_the_first_block() -> None:
    calendars = FakeCalendars()
    pending = proof.stamp(DATA, calendars.submit, proof.CallBudget(), NONCE)
    budget = proof.CallBudget()
    upgraded, changed = proof.upgrade(pending, calendars.fetch, budget)
    status = proof.describe(upgraded, DATA)
    assert changed and status.complete and status.bitcoin_heights == [926_000]
    assert budget.calls == 1
    assert proof.upgrade(upgraded, calendars.fetch, budget) == (upgraded, False)


def test_a_calendar_without_its_block_yet_leaves_the_proof_unchanged() -> None:
    pending = proof.stamp(DATA, FakeCalendars().submit, proof.CallBudget(), NONCE)
    waiting = FakeCalendars(ready=False)
    assert proof.upgrade(pending, waiting.fetch, proof.CallBudget()) == (pending, False)
    assert len(waiting.fetched) == 3


def test_a_proof_does_not_cover_another_file() -> None:
    pending = proof.stamp(DATA, FakeCalendars().submit, proof.CallBudget(), NONCE)
    assert not proof.describe(pending, DATA + b" ").digest_matches


@pytest.mark.parametrize(
    ("uploaded", "expected"),
    [
        (datetime(2026, 12, 2, 10, 59, tzinfo=UTC), "avant midi la veille"),
        (datetime(2026, 12, 2, 22, 59, tzinfo=UTC), "avant le jour prévu"),
        (datetime(2026, 12, 2, 23, 0, tzinfo=UTC), "tardive"),
    ],
)
def test_the_release_time_is_classed_against_paris_noon_and_midnight(
    uploaded: datetime, expected: str
) -> None:
    assert proof.release_timing(uploaded, DAY) == expected


def release(digest: str, immutable: bool = True, at: str = "2026-12-02T10:30:00Z") -> Any:
    return {"immutable": immutable, "assets": [{"digest": digest, "created_at": at}]}


def test_assess_accepts_a_locked_release_with_the_same_digest_and_a_matching_proof() -> None:
    ots = proof.stamp(DATA, FakeCalendars().submit, proof.CallBudget(), NONCE)
    end = datetime(2026, 12, 2, 10, 25, tzinfo=UTC)
    good = proof.assess(DAY, DATA, release(f"sha256:{proof.sha256_hex(DATA)}"), ots, end)
    assert good["publication_conforme"] and good["ancrage_conforme"]
    assert good["heure_de_depot"] == "avant midi la veille"
    assert good["depot_apres_la_prevision_min"] == 5.0 and good["depot_dans_les_10_minutes"]
    assert good["ancrage"] == "en attente du bloc"


def test_assess_rejects_a_missing_unlocked_or_different_release_or_proof() -> None:
    digest = f"sha256:{proof.sha256_hex(DATA)}"
    assert not proof.assess(DAY, DATA, None, None)["publication_conforme"]
    assert not proof.assess(DAY, DATA, release(digest, immutable=False), None)[
        "publication_conforme"
    ]
    assert not proof.assess(DAY, DATA, release("sha256:00"), None)["publication_conforme"]
    other = proof.stamp(b"autre", FakeCalendars().submit, proof.CallBudget(), NONCE)
    result = proof.assess(DAY, DATA, release(digest), other)
    assert result["ancrage"] == "empreinte différente" and not result["ancrage_conforme"]


def test_the_script_anchors_the_day_once_and_upgrades_older_proofs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = load_script()
    calendars = FakeCalendars(ready=False)
    monkeypatch.setattr(script, "submit", calendars.submit)
    monkeypatch.setattr(script, "fetch", calendars.fetch)
    (tmp_path / "previsions").mkdir()
    (tmp_path / "previsions" / "2026-12-03.json").write_bytes(DATA)
    assert script.anchor(tmp_path, "2026-12-03") == 0
    first = (tmp_path / "preuves" / "2026-12-03.json.ots").read_bytes()
    assert len(calendars.sent) == 3 and len(calendars.fetched) == 3
    calendars.ready = True
    assert script.anchor(tmp_path, "2026-12-03") == 0  # déjà ancré : seulement complété
    assert len(calendars.sent) == 3
    after = (tmp_path / "preuves" / "2026-12-03.json.ots").read_bytes()
    assert after != first and proof.describe(after, DATA).complete


def test_the_script_reports_a_missing_proof_without_touching_the_published_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = load_script()
    monkeypatch.setattr(script, "submit", FakeCalendars(down=proof.CALENDARS).submit)
    (tmp_path / "absences").mkdir()
    (tmp_path / "absences" / "2026-12-03.json").write_bytes(DATA)
    assert script.anchor(tmp_path, "2026-12-03") == 1
    assert not (tmp_path / "preuves" / "2026-12-03.json.ots").exists()
    assert (tmp_path / "absences" / "2026-12-03.json").read_bytes() == DATA


def test_the_script_accepts_only_a_plain_day_and_exactly_one_published_file(
    tmp_path: Path,
) -> None:
    script = load_script()
    with pytest.raises(ValueError):
        script.day_or_empty("../../etc")
    with pytest.raises(proof.ProofError, match="0 fichier"):
        script.published_file(tmp_path, "2026-12-03")
    for folder in ("previsions", "absences"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "2026-12-03.json").write_bytes(DATA)
    with pytest.raises(proof.ProofError, match="2 fichier"):
        script.published_file(tmp_path, "2026-12-03")
