"""Chaîne quotidienne de la v0.4 (journal des choix, entrée 27).

Pour le jour livré D, avant midi, heure de Paris, la veille : la prévision centrale des
demi-heures de D par le modèle figé, les cinq quantiles de la fourchette figée et le volume au
quantile q de la v0.3, étiqueté « règle de la v0.3, non validée ».

Les fonctions de ce module sont pures : elles ne font aucun appel réseau. Le script
`scripts/pipeline/daily_forecast.py` télécharge les entrées et écrit les fichiers.
"""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from day_ahead_load import calendar_features as cal
from day_ahead_load import frozen
from day_ahead_load import modelling as md
from day_ahead_load import references as refs
from day_ahead_load import table as tb
from day_ahead_load import weather_features as wf

PARIS = "Europe/Paris"
LEVEL_RULE_M3 = "règle M+3"
SAFETY_MARGIN = timedelta(hours=2)
# Entrée 33, complément du 02/12/2026 : calcul de secours permis seulement 30 minutes avant
# midi ; un départ n'attend la météo du jour que dans les 4 heures qui précèdent.
FALLBACK_MARGIN = timedelta(minutes=30)
WAITING_WINDOW = timedelta(hours=4)
RUN_DAYS_BACK = 4  # calculs de D-4 à D-1 : lissage sur 72 h et heures de D
LABELS = [
    "prévisions produites par ce projet, pas des données RTE",
    "modèle et fourchette figés à la fin de la validation (31/08/2025), test fermé",
    f"volume au quantile q : {frozen.PURCHASE_LABEL}",
]
SOURCES = {
    "consommation": "éCO2mix (RTE, via ODRÉ), Licence Ouverte 2.0 : niveau des 52 semaines",
    "meteo": "Open-Meteo, calculs ECMWF IFS de 00 UTC, CC BY 4.0 : indice national",
}


def delivered_day(now: datetime) -> date:
    """Le jour livré prévu par une exécution : le lendemain, heure de Paris."""
    local = pd.Timestamp(now).tz_convert(PARIS)
    return (local + pd.Timedelta(days=1)).date()


def deadline(day: date) -> pd.Timestamp:
    """Midi, heure de Paris, la veille du jour livré, en UTC."""
    noon = pd.Timestamp(day - timedelta(days=1)).replace(hour=12).tz_localize(PARIS)
    return noon.tz_convert("UTC")


def run_ready(now: datetime, deposit: datetime) -> bool:
    """Le calcul est utilisable 2 h après son dépôt sur la copie AWS d'Open-Meteo (ADR 0001)."""
    return pd.Timestamp(deposit) + SAFETY_MARGIN <= pd.Timestamp(now)


def fallback_limit(day: date) -> pd.Timestamp:
    """30 minutes avant midi, heure de Paris, la veille : avant, jamais de calcul de secours.

    Entrée 33, complément du 02/12/2026.
    """
    return deadline(day) - FALLBACK_MARGIN


def waiting_decision(now: datetime, day: date) -> str:
    """Ce que fait un départ quand la météo du jour n'est pas encore utilisable (entrée 33).

    « arreter » s'il reste plus de 4 heures avant la limite : un départ suivant prendra le
    relais ; « secours » à partir de la limite ; « attendre » entre les deux.
    """
    limit = fallback_limit(day)
    moment = pd.Timestamp(now)
    if moment >= limit:
        return "secours"
    return "arreter" if moment < limit - WAITING_WINDOW else "attendre"


def scheduled_delay_hours(schedule: str, started: datetime) -> float | None:
    """Retard d'un départ programmé « M H * * * » sur sa dernière heure prévue, en heures.

    Rend None si l'expression n'a pas cette forme. Un retard de plus de 24 heures ne peut pas
    être distingué d'un retard plus court du départ du lendemain.
    """
    parts = schedule.split()
    if len(parts) != 5 or parts[2:] != ["*", "*", "*"] or not all(p.isdigit() for p in parts[:2]):
        return None
    minute, hour = int(parts[0]), int(parts[1])
    moment = pd.Timestamp(started).tz_convert("UTC")
    planned = moment.normalize() + pd.Timedelta(hours=hour, minutes=minute)
    if planned > moment:
        planned -= pd.Timedelta(days=1)
    return round((moment - planned).total_seconds() / 3600, 2)


def on_time(completed: datetime, day: date) -> str:
    """Statut jugé sur l'heure de fin de l'étape de prévision, enregistrée par GitHub."""
    return "à l'heure" if pd.Timestamp(completed) <= deadline(day) else "en retard"


def run_from_csv(text: str) -> pd.DataFrame:
    frame = pd.read_csv(io.StringIO(text), index_col="heure")
    frame.index = pd.DatetimeIndex(frame.index).tz_convert("UTC")
    return frame.astype(float)


def run_to_csv(frame: pd.DataFrame) -> str:
    out = frame[list(wf.VARIABLES)].copy()
    out.index = pd.DatetimeIndex(out.index).strftime("%Y-%m-%dT%H:%MZ")
    out.index.name = "heure"
    return str(out.round(3).to_csv(lineterminator="\n"))


def runs_frame(runs: dict[date, pd.DataFrame]) -> pd.DataFrame:
    """Calculs stockés, indexés par (jour du calcul, heure UTC), comme `runs_index`."""
    if not runs:
        return pd.DataFrame(
            columns=list(wf.VARIABLES),
            index=pd.MultiIndex.from_arrays([[], []], names=["calcul", "heure"]),
        )
    return pd.concat(runs, names=["calcul", "heure"]).sort_index()


@dataclass(frozen=True)
class Inputs:
    """Ce que la chaîne sait à midi la veille du jour livré."""

    day: date
    runs: pd.DataFrame  # indice national de chaque calcul de 00 UTC, (calcul, heure)
    level: float | None  # niveau des 52 semaines, connu à midi la veille
    level_rule: str | None = None  # règle qui a donné ce niveau (entrée 29)


def features(inputs: Inputs) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variables des demi-heures du jour livré, et journal du calcul de secours."""
    rows = tb.half_hour_grid(inputs.day, inputs.day)
    rows = rows.join(cal.daily_calendar(inputs.day, inputs.day), on="jour")
    rows[tb.LEVEL] = np.nan if inputs.level is None else inputs.level
    weather, log = wf.forecast_features(rows, inputs.runs)
    return rows.join(weather), log


def weather_runs_used(inputs: Inputs) -> dict[str, list[str]]:
    """Pour chaque variable, les calculs de 00 UTC qui ont fourni ses heures.

    La température couvre aussi les heures de ses lissages (jusqu'à 72 h avant la première
    demi-heure) ; les autres variables, les seules heures du jour livré.
    """
    hourly = wf.seen_at_decision(inputs.runs, wf.own_day_hours(inputs.runs), inputs.day)
    rows = tb.half_hour_grid(inputs.day, inputs.day)
    ends = pd.DatetimeIndex(rows.index)
    hours = pd.DatetimeIndex(hourly.runs.index)
    last = ends.max() + timedelta(hours=1)
    out = {}
    for name in wf.VARIABLES:
        back = max(wf.SMOOTHING_HOURS) + 1 if name == wf.TEMPERATURE else 1
        keep = np.asarray((hours >= ends.min() - timedelta(hours=back)) & (hours <= last))
        out[name] = sorted({f"{d}T00:00Z" for d in hourly.runs.loc[keep, name].dropna()})
    return out


@dataclass(frozen=True)
class Absence:
    day: date
    cause: str


def forecast(
    inputs: Inputs, model_text: str, offsets: dict[str, dict[str, float]]
) -> pd.DataFrame | Absence:
    """Prévision, quantiles et volume au quantile q ; une absence si une entrée manque."""
    if inputs.level is None or not np.isfinite(inputs.level):
        return Absence(inputs.day, "niveau des 52 semaines absent")
    table, _ = features(inputs)
    missing = [c for c in md.FEATURES if table[c].isna().any()]
    if missing:
        return Absence(inputs.day, f"entrées manquantes après le calcul de secours : {missing}")
    booster = lgb.Booster(model_str=model_text)
    point = np.asarray(booster.predict(md.design(table)), dtype=float)
    out = pd.DataFrame(
        {"jour": table["jour"], "demi_heure": table["demi_heure"]}, index=table.index
    )
    out["prevision"] = point
    slots = table["demi_heure"].astype(int).astype(str)
    for level in frozen.OFFSET_LEVELS:
        shift = np.array([offsets[s][str(level)] for s in slots])
        name = "achat_q" if level == frozen.PURCHASE_Q else f"q{level}"
        out[name] = point + shift
    return out


def core(
    day: date, prediction: pd.DataFrame, inputs: Inputs, meta: dict[str, Any]
) -> dict[str, Any]:
    """Contenu de prévision dont l'empreinte est publiée : tout sauf les champs d'exécution."""
    local = pd.DatetimeIndex(prediction.index).tz_convert(PARIS)
    rows = []
    ends = pd.DatetimeIndex(prediction.index)
    for end, (_, row), paris in zip(ends, prediction.iterrows(), local, strict=True):
        rows.append(
            {
                "fin_utc": end.strftime("%Y-%m-%dT%H:%MZ"),
                "heure_paris": paris.strftime("%Y-%m-%d %H:%M %z"),
                "prevision_mw": round(float(row["prevision"]), 1),
                "quantiles_mw": {
                    str(lv): round(float(row[f"q{lv}"]), 1) for lv in frozen.OFFSET_LEVELS[:-1]
                },
                "achat_au_quantile_q_mw": round(float(row["achat_q"]), 1),
            }
        )
    return {
        "jour_livre": str(day),
        "decision_au_plus_tard_utc": deadline(day).strftime("%Y-%m-%dT%H:%MZ"),
        "etiquettes": LABELS,
        "sources": SOURCES,
        "quantile_d_achat": {"q": frozen.PURCHASE_Q, "etiquette": frozen.PURCHASE_LABEL},
        "niveau_52_semaines_mw": None if inputs.level is None else round(inputs.level, 1),
        "regle_du_niveau": inputs.level_rule,
        "calculs_meteo_utilises": weather_runs_used(inputs),
        "artefacts": meta,
        "demi_heures": rows,
    }


def canonical(content: dict[str, Any]) -> str:
    return json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def content_sha256(content: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(content).encode("utf-8")).hexdigest()


def write_once(path: Path, text: str) -> bool:
    """Écrit le fichier s'il n'existe pas encore ; ne l'écrase jamais. Renvoie s'il a écrit."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(text)
    return True


def now_utc() -> datetime:
    return datetime.now(UTC)


def consolidated_end(target: pd.Series) -> pd.Timestamp:
    """Fin (exclue, heure de Paris) du dernier mois entièrement couvert par le consolidé."""
    last = pd.Timestamp(pd.DatetimeIndex(target.index).max()).tz_convert(PARIS)
    after = last + pd.Timedelta(minutes=30)
    if after == after.normalize().replace(day=1):
        return after  # la dernière demi-heure ferme son mois
    return last.normalize().replace(day=1)


def levels_with_fallback(
    target: pd.Series, days: list[date]
) -> tuple[dict[str, float | None], dict[str, str]]:
    """Niveaux des 52 semaines de `days`, avec le repli de l'entrée 29 du journal des choix.

    Règle M+3 quand sa fenêtre est complète ; sinon, fenêtre arrêtée à la fin du dernier mois
    entièrement couvert par le consolidé `target` (jamais après la fin M+3), même seuil de
    complétude. Renvoie les niveaux (None si aucune fenêtre complète) et la règle de chacun.
    """
    primary = tb.level_by_day(target, days)
    decision = pd.DatetimeIndex([pd.Timestamp(d) - refs.DAY + refs.DECISION_HOUR for d in days])
    m3_ends = refs.consolidated_available_until(decision)
    published = consolidated_end(target)
    stamps = pd.DatetimeIndex(target.index)
    first_known = stamps.min()
    levels: dict[str, float | None] = {}
    rules: dict[str, str] = {}
    for day, value, m3_end in zip(days, primary.to_numpy(), m3_ends, strict=True):
        key = str(day)
        if np.isfinite(value):
            levels[key], rules[key] = round(float(value), 1), LEVEL_RULE_M3
            continue
        end = min(published, pd.Timestamp(m3_end).tz_localize(PARIS))
        start = end - pd.Timedelta(weeks=tb.LEVEL_WEEKS)
        window = target[(stamps >= start) & (stamps < end)]
        expected = (end - start) / pd.Timedelta(minutes=30)
        if start >= first_known and len(window) >= tb.LEVEL_MIN_SHARE * expected:
            last_day = (end - pd.Timedelta(days=1)).strftime("%d/%m/%Y")
            levels[key] = round(float(window.mean()), 1)
            rules[key] = f"repli : 52 semaines arrêtées au {last_day} (entrée 29)"
        else:
            levels[key] = None
    return levels, rules


def merge_rules(
    previous_levels: dict[str, float | None],
    previous_rules: dict[str, str],
    merged_levels: dict[str, float | None],
    computed_rules: dict[str, str],
) -> dict[str, str]:
    """Règle de chaque niveau publié : celle d'un niveau déjà publié ne change jamais."""
    rules = dict(previous_rules)
    for day, value in merged_levels.items():
        if value is not None and previous_levels.get(day) is None and day in computed_rules:
            rules[day] = computed_rules[day]
    return dict(sorted(rules.items()))


def merge_levels(
    existing: dict[str, float | None], computed: dict[str, float | None], now: datetime
) -> dict[str, float | None]:
    """Complète les niveaux d'un mois sans jamais réécrire le passé.

    Une valeur déjà publiée ne change pas. Un niveau vide n'est rempli que si la décision de
    son jour livré (midi la veille) est encore à venir : un jour passé sans niveau reste sans
    prévision, jamais rattrapé après coup.
    """
    merged = dict(existing)
    for day, value in computed.items():
        if merged.get(day) is not None:
            continue
        if deadline(date.fromisoformat(day)) > pd.Timestamp(now):
            merged[day] = value
        else:
            merged.setdefault(day, None)
    return dict(sorted(merged.items()))
