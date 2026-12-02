"""Preuve durable de l'heure des fichiers publiés par la chaîne (journal des choix, entrée 32).

Deux preuves par fichier : une publication GitHub verrouillée, créée par le workflow, et un
ancrage OpenTimestamps de l'empreinte sha256 du fichier, construit ici. Seule l'empreinte part
vers les calendriers, jamais le fichier.

Les fonctions de ce module ne font aucun appel réseau : l'envoi d'une empreinte à un calendrier
et la lecture d'un complément leur sont passés en argument, ce qui permet de les tester avec un
calendrier factice. Chaque appel est décompté d'un budget plafonné.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
from opentimestamps.calendar import DEFAULT_CALENDAR_WHITELIST
from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
from opentimestamps.core.op import OpAppend, OpSHA256
from opentimestamps.core.serialize import BytesDeserializationContext, BytesSerializationContext
from opentimestamps.core.timestamp import DetachedTimestampFile, Timestamp

from day_ahead_load import daily

# Trois agrégateurs tenus par trois opérateurs différents : la preuve tient si l'un s'arrête.
CALENDARS = (
    "https://a.pool.opentimestamps.org",
    "https://a.pool.eternitywall.com",
    "https://ots.btc.catallaxy.com",
)
MIN_ANSWERS = 2
MAX_CALLS_PER_RUN = 10
# Critère de l'entrée 32 : la publication suit de moins de 10 minutes la fin de la prévision.
RELEASE_DELAY = timedelta(minutes=10)

# url du calendrier, message -> horodatage renvoyé par le calendrier
Submit = Callable[[str, bytes], Any]
Fetch = Callable[[str, bytes], Any]


class ProofError(RuntimeError):
    """La preuve n'a pas pu être construite."""


class BudgetExhaustedError(ProofError):
    """Le plafond d'appels aux calendriers de l'exécution est atteint."""


@dataclass
class CallBudget:
    """Plafond d'appels aux calendriers pour une exécution (entrée 32, point 5)."""

    cap: int = MAX_CALLS_PER_RUN
    calls: int = 0

    def spend(self) -> None:
        if self.calls >= self.cap:
            raise BudgetExhaustedError(f"plafond de {self.cap} appels aux calendriers atteint")
        self.calls += 1


@dataclass
class Status:
    """Ce qu'un fichier de preuve OpenTimestamps établit pour un fichier publié."""

    digest_matches: bool
    complete: bool
    bitcoin_heights: list[int] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _serialize(detached: Any) -> bytes:
    ctx = BytesSerializationContext()
    detached.serialize(ctx)
    return bytes(ctx.getbytes())


def _deserialize(proof: bytes) -> Any:
    return DetachedTimestampFile.deserialize(BytesDeserializationContext(proof))


def _is_complete(timestamp: Any) -> bool:
    return any(
        isinstance(attestation, BitcoinBlockHeaderAttestation)
        for _, attestation in timestamp.all_attestations()
    )


def _pending_stamps(timestamp: Any) -> Iterator[tuple[Any, str]]:
    """Chaque nœud qui attend un calendrier, avec l'adresse de ce calendrier."""
    for attestation in sorted(timestamp.attestations, key=repr):
        if isinstance(attestation, PendingAttestation):
            yield timestamp, attestation.uri
    for child in timestamp.ops.values():
        yield from _pending_stamps(child)


def stamp(data: bytes, submit: Submit, budget: CallBudget, nonce: bytes) -> bytes:
    """Fichier de preuve OpenTimestamps, encore incomplet, pour les octets `data`.

    Le nombre aléatoire `nonce` est ajouté avant l'envoi, comme le fait l'outil officiel : un
    calendrier ne reçoit qu'une valeur sans rapport visible avec le fichier.
    """
    if len(nonce) != 16:
        raise ValueError("le nombre aléatoire doit faire 16 octets")
    detached = DetachedTimestampFile(OpSHA256(), Timestamp(hashlib.sha256(data).digest()))
    tip = detached.timestamp.ops.add(OpAppend(nonce)).ops.add(OpSHA256())
    answers, errors = 0, []
    for url in CALENDARS:
        budget.spend()
        try:
            tip.merge(submit(url, tip.msg))
            answers += 1
        except Exception as error:  # la bibliothèque lève des Exception nues
            errors.append(f"{url} : {error}")
    if answers < MIN_ANSWERS:
        raise ProofError(
            f"{answers} calendrier(s) sur {len(CALENDARS)} ont répondu, "
            f"{MIN_ANSWERS} demandés : " + " ; ".join(errors)
        )
    return _serialize(detached)


def upgrade(proof: bytes, fetch: Fetch, budget: CallBudget) -> tuple[bytes, bool]:
    """Demande aux calendriers le complément Bitcoin d'une preuve incomplète.

    Renvoie la preuve, complétée si possible, et si elle a changé. Un calendrier qui n'a pas
    encore le complément n'est pas une erreur : la preuve sera complétée plus tard.
    """
    detached = _deserialize(proof)
    if _is_complete(detached.timestamp):
        return proof, False
    changed = False
    for node, uri in list(_pending_stamps(detached.timestamp)):
        if uri not in DEFAULT_CALENDAR_WHITELIST:
            continue
        budget.spend()
        try:
            node.merge(fetch(uri, node.msg))
            changed = True
        except Exception as error:  # complément pas encore prêt, ou coupure
            print(f"calendrier {uri} : {error}")
            continue
        if _is_complete(detached.timestamp):
            break
    return (_serialize(detached), True) if changed else (proof, False)


def describe(proof: bytes, data: bytes) -> Status:
    """Ce que la preuve établit pour `data`, sans appel réseau ni nœud Bitcoin.

    La vérification de l'en-tête du bloc dans la chaîne Bitcoin reste à faire par un nœud.
    """
    detached = _deserialize(proof)
    attestations = [attestation for _, attestation in detached.timestamp.all_attestations()]
    return Status(
        digest_matches=detached.file_digest == hashlib.sha256(data).digest(),
        complete=_is_complete(detached.timestamp),
        bitcoin_heights=sorted(
            a.height for a in attestations if isinstance(a, BitcoinBlockHeaderAttestation)
        ),
        pending=sorted({a.uri for a in attestations if isinstance(a, PendingAttestation)}),
    )


def release_timing(uploaded: datetime, day: date) -> str:
    """Classe l'heure de dépôt de la pièce jointe de la publication GitHub (entrée 32)."""
    moment = pd.Timestamp(uploaded).tz_convert("UTC")
    if moment <= daily.deadline(day):
        return "avant midi la veille"
    start = pd.Timestamp(day).tz_localize(daily.PARIS).tz_convert("UTC")
    return "avant le jour prévu" if moment < start else "tardive"


def assess(
    day: date,
    data: bytes,
    release: dict[str, Any] | None,
    ots: bytes | None,
    forecast_end: datetime | None = None,
) -> dict[str, Any]:
    """Vérifie les deux preuves d'un fichier publié (entrée 32, point 6), sans appel réseau.

    `release` est la publication `preuve-AAAA-MM-JJ` lue sur l'API publique de GitHub, ou None ;
    `ots` le fichier de preuve OpenTimestamps, ou None ; `forecast_end` l'heure de fin de l'étape
    de prévision enregistrée dans le fichier, s'il y en a une.
    """
    digest = sha256_hex(data)
    result: dict[str, Any] = {"jour": str(day), "empreinte_sha256": digest}
    assets = (release or {}).get("assets") or []
    if release is None or len(assets) != 1:
        result["publication"] = "absente" if release is None else "pièces jointes inattendues"
        result["publication_conforme"] = False
    else:
        uploaded = datetime.fromisoformat(str(assets[0]["created_at"]).replace("Z", "+00:00"))
        same = assets[0].get("digest") == f"sha256:{digest}"
        locked = release.get("immutable") is True
        result.update(
            {
                "publication": "verrouillée" if locked else "non verrouillée",
                "empreinte_identique": same,
                "depot_utc": uploaded.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "heure_de_depot": release_timing(uploaded, day),
                "publication_conforme": locked and same,
            }
        )
        if forecast_end is not None:
            delay = pd.Timestamp(uploaded) - pd.Timestamp(forecast_end)
            result["depot_apres_la_prevision_min"] = round(delay.total_seconds() / 60, 1)
            result["depot_dans_les_10_minutes"] = bool(delay <= RELEASE_DELAY)
    if ots is None:
        result["ancrage"] = "absent"
        result["ancrage_conforme"] = False
    else:
        status = describe(ots, data)
        if not status.digest_matches:
            result["ancrage"] = "empreinte différente"
        elif status.complete:
            result["ancrage"] = "complet"
            result["blocs_bitcoin"] = status.bitcoin_heights
        else:
            result["ancrage"] = "en attente du bloc"
            result["calendriers_en_attente"] = status.pending
        result["ancrage_conforme"] = status.digest_matches
    return result
