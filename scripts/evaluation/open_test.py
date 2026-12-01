"""v1.0 : ouverture unique du test, ou essai à blanc sur la validation (entrée 31).

    uv run python scripts/evaluation/open_test.py --periode validation   # essai à blanc
    uv run python scripts/evaluation/open_test.py --periode test         # une seule fois

Reprend sans rien changer la procédure des ADR 0001, 0004 et 0005, avec le code de la v0.2
(`compare_intervals.py`) et de la v0.3 (`compute_purchase.py`) : réentraînement mensuel,
fourchette Q1, référence J-7 et sa fourchette, achat au quantile q, références de RTE.

- `validation` : doit retrouver chaque chiffre déjà publié, sinon s'arrête en erreur.
- `test` : refuse de tourner tant que `guard.TEST_OPEN` est faux, et refuse de réécrire un
  résultat existant : l'ouverture n'a lieu qu'une fois.

Ne lit que le cache local, aucun appel réseau. N'écrit que des chiffres agrégés.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from day_ahead_load import assessment as ass
from day_ahead_load import decision as dec
from day_ahead_load import diagnostics, eco2mix, entsoe, frozen, guard
from day_ahead_load import modelling as md
from day_ahead_load import references as refs
from day_ahead_load import table as tb
from day_ahead_load import temperature_index as ti
from day_ahead_load import uncertainty as unc
from day_ahead_load import weather_features as wf
from day_ahead_load.weather_points import POINTS

ECO2MIX = Path("data/raw/eco2mix/2026-11-14")
WEATHER = Path("data/raw/meteo")
PRICES = Path("data/raw/entsoe/prix-des-ecarts")
WEIGHTS = Path("docs/v0.0-faisabilite/data/indice-temperature-poids.json")
INTERVALS = Path("docs/v0.2-incertitude/data/intervalles.json")
PURCHASE = Path("docs/v0.3-decision/data/decision-achat.json")
OUTPUT = Path("docs/v1.0-test/data")
FIRST_DAY = date(2012, 1, 1)
REFERENCE_HISTORY_FIRST = date(2023, 1, 1)
REFERENCE_PRICE = 61.1
SHARE = 0.01
CYCLE_CHANGE = date(2026, 5, 13)


@dataclass(frozen=True)
class Period:
    name: str
    first: date  # premier jour livré de la période
    last: date
    evaluation_first: date  # premier jour jugé pour la fourchette
    months: tuple[str, str]  # mois des modèles mensuels, de la validation à la fin
    purchase: tuple[date, date]  # jours jugés pour la décision d'achat


VALIDATION = Period(
    "validation",
    tb.VALIDATION[0],
    tb.VALIDATION[1],
    date(2024, 9, 2),
    ("2024-03", "2025-08"),
    (date(2025, 1, 1), date(2025, 8, 31)),
)
TEST = Period(
    "test", tb.TEST[0], tb.TEST[1], tb.TEST[0], ("2024-03", "2026-08"), (tb.TEST[0], tb.TEST[1])
)


def between(days: pd.Series, first: date, last: date) -> np.ndarray:
    d = pd.to_datetime(days)
    return np.asarray((d >= pd.Timestamp(first)) & (d <= pd.Timestamp(last)))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit() -> str:
    command = ["git", "rev-parse", "HEAD"]  # commande fixe, sans entrée extérieure
    run = subprocess.run(command, check=True, capture_output=True, text=True)  # noqa: S603, S607
    return run.stdout.strip()


def interval_metrics(truth: np.ndarray, quantiles: pd.DataFrame) -> dict[str, Any]:
    return {
        "demi_heures": len(truth),
        "couverture_80_pct": round(float(unc.covered(truth, quantiles, "80").mean() * 100), 2),
        "couverture_95_pct": round(float(unc.covered(truth, quantiles, "95").mean() * 100), 2),
        "largeur_80_mw": round(float(unc.width(quantiles, "80").mean()), 1),
        "largeur_95_mw": round(float(unc.width(quantiles, "95").mean()), 1),
        "pinball_moyen_mw": round(float(unc.mean_pinball(truth, quantiles).mean()), 2),
    }


def by_group(truth: np.ndarray, quantiles: pd.DataFrame, labels: list[str]) -> dict[str, Any]:
    key = np.asarray(labels)
    return {
        str(g): interval_metrics(truth[key == g], quantiles[key == g]) for g in sorted(set(labels))
    }


def mape_by_group(truth: np.ndarray, point: np.ndarray, labels: list[str]) -> dict[str, float]:
    key = np.asarray(labels)
    return {
        str(g): round(float(ass.ape(truth[key == g], point[key == g]).mean()), 3)
        for g in sorted(set(labels))
    }


def verdict_mape(ratio: float) -> str:
    if ratio <= 0.5:
        return "réussite"
    return "échec" if ratio > 0.75 else "insuffisant"


def fr(value: float, digits: int = 1) -> str:
    """Nombre à la française : virgule décimale, espace fine pour les milliers."""
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


OUTCOME = {
    "réussite": "Objectif atteint",
    "insuffisant": "Objectif non atteint (résultat insuffisant)",
    "échec": "Objectif manqué",
}


def plain_mape(verdict: str, shown: bool, model: float, naive: float, high: float) -> str:
    """Le seuil est « au moins 2 fois moins d'erreur que de répéter la semaine précédente »."""
    if verdict == "réussite" and shown:
        head = "Objectif atteint, avec une marge sûre"
    elif verdict == "réussite":
        head = "Objectif atteint, de justesse"
    else:
        head = OUTCOME[verdict]
    text = (
        f"{head} : la prévision fait {fr(naive / model)} fois moins d'erreur que de répéter "
        f"la semaine précédente ({fr(model, 2)} % contre {fr(naive, 2)} % d'erreur moyenne). "
        "L'objectif demandait au moins 2 fois moins."
    )
    if verdict == "réussite" and not shown:
        text += (
            " Avec les mêmes données découpées autrement, ce rapport pourrait descendre à "
            f"{fr(1 / high, 2)} fois, juste sous l'objectif."
        )
    return text


def plain_coverage(verdict: str, c80: float, c95: float) -> str:
    return (
        f"{OUTCOME[verdict]} : la fourchette censée contenir la consommation réelle 8 fois "
        f"sur 10 l'a contenue {fr(c80)} % du temps (attendu : entre 75 et 85 %) ; celle censée "
        f"la contenir 19 fois sur 20, {fr(c95)} % du temps (attendu : entre 92 et 98 %)."
    )


def plain_quality(verdict: str, shown: bool, model: float, reference: float) -> str:
    noise = (
        "et l'écart est assez net pour ne pas être dû au hasard"
        if shown
        else "mais l'écart reste compatible avec le hasard"
    )
    return (
        f"{OUTCOME[verdict]}, {noise} : la fourchette est {fr(reference / model)} fois plus "
        "précise que celle qu'on obtiendrait en partant de la consommation de la semaine "
        "précédente."
    )


def plain_decision(verdict: str, shown: bool, difference: float, low: float, high: float) -> str:
    if verdict == "réussite" and not shown:
        head = "Objectif atteint sur le papier, mais aucun gain démontré"
    elif verdict == "réussite":
        head = "Objectif atteint, avec un gain démontré"
    elif low > 0:
        head = "Objectif manqué, et la perte est démontrée"
    else:
        head = "Objectif manqué"
    move = "de moins" if difference < 0 else "de plus"
    return (
        f"{head} : acheter selon la règle coûte {fr(abs(difference), 0)} € {move} qu'acheter "
        "la prévision centrale, pour un fournisseur à 1 % de part de marché. Avec les mêmes "
        f"données découpées autrement, l'écart irait {span(low, high)}."
    )


def amount(value: float) -> str:
    """Un écart de coût en clair : négatif = gain, positif = perte."""
    return f"un gain de {fr(-value, 0)} €" if value < 0 else f"une perte de {fr(value, 0)} €"


def span(low: float, high: float) -> str:
    """Les deux bornes de l'intervalle en clair, sans « gain négatif » ni « perte négative »."""
    if low >= 0:
        return f"d'une perte de {fr(low, 0)} € à une perte de {fr(high, 0)} €"
    if high <= 0:
        return f"d'un gain de {fr(-high, 0)} € à un gain de {fr(-low, 0)} €"
    return f"d'{amount(low)} à {amount(high)}"


def check(name: str, found: float, expected: float) -> None:
    """Essai à blanc : un chiffre publié doit être retrouvé exactement."""
    if found != expected:
        raise RuntimeError(f"essai à blanc : {name} vaut {found}, attendu {expected}")


def main() -> None:  # noqa: PLR0915 - un seul déroulé, dans l'ordre de l'entrée 31
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--periode", choices=["validation", "test"], required=True)
    args = parser.parse_args()
    period = TEST if args.periode == "test" else VALIDATION
    output = OUTPUT / f"{'ouverture-test' if period is TEST else 'essai-validation'}.json"
    if period is TEST:
        if not guard.TEST_OPEN:
            raise SystemExit("le test est fermé : guard.TEST_OPEN doit passer à True (entrée 31)")
        if output.exists():
            raise SystemExit(f"{output} existe déjà : le test ne s'ouvre qu'une fois")

    paths = [ECO2MIX / f"{name}.parquet" for name in eco2mix.DATASETS]
    instants, _ = diagnostics.with_local_instants(diagnostics.read_raw(paths))
    stored = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    weights = ti.normalize(stored["resultats"]["consommation"]["poids_sur_2016_2023"])
    archive = wf.archive_index(WEATHER, "era5", POINTS, weights)
    runs = wf.runs_index(WEATHER, POINTS, weights)
    table = tb.build(
        instants, archive, runs, FIRST_DAY, period.last, open_test=period is TEST
    ).table

    # Lignes d'apprentissage : ERA5 partout, y compris sur les jours déjà passés après le
    # 14/03/2024 (validation, puis test), comme pour les modèles mensuels de la v0.2.
    after_training = table[table["periode"].isin(["validation", "test"])]
    observed = wf.half_hour_features(pd.DatetimeIndex(after_training.index), archive)
    train_table = table.copy()
    train_table.loc[after_training.index, list(observed.columns)] = observed.to_numpy()

    # Procédure mensuelle : chaque modèle prévoit son mois avec la météo prévue de la veille.
    forecast_rows = after_training
    monthly = pd.Series(np.nan, index=forecast_rows.index)
    trace = []
    month_of = pd.to_datetime(forecast_rows["jour"]).dt.to_period("M")
    for p in pd.period_range(*period.months, freq="M"):
        month = p.start_time.date()
        model = md.fit_monthly(md.monthly_training_rows(train_table, month), month)
        part = forecast_rows[np.asarray(month_of == p)]
        monthly[part.index] = np.asarray(model.booster.predict(md.design(part)), dtype=float)
        trace.append(
            {
                "mois": str(p),
                "derniere_ligne_entrainement": str(model.last_training_day),
                "fin_autorisee": str(md.training_cutoff(month)),
                "lignes": model.rows,
            }
        )
    if monthly.isna().any():
        raise RuntimeError("jour sans prévision mensuelle")

    known = forecast_rows[forecast_rows[tb.TARGET].notna()]
    residuals = known[tb.TARGET] - monthly[known.index]
    rows = known[between(known["jour"], period.first, period.last)]
    truth_all = rows[tb.TARGET].to_numpy(dtype=float)
    point_all = monthly[rows.index].to_numpy()

    official = json.loads(INTERVALS.read_text(encoding="utf-8"))
    if period is VALIDATION:
        published = official["procedure_mensuelle"]["mape_information"]["toute_la_validation"]
        check(
            "MAPE de la validation",
            round(md.mape(rows[tb.TARGET], point_all), 3),
            published["mape_mensuelle_pct"],
        )

    # Fourchette Q1 et référence de quantiles J-7 (ADR 0001), sur les mêmes demi-heures.
    levels = sorted({*unc.LEVELS, frozen.PURCHASE_Q})
    q1 = unc.calibrate(monthly[rows.index], rows, residuals, known, unc.group_q1, levels=levels)
    with_target = table[table[tb.TARGET].notna()]
    wall_all = pd.DatetimeIndex(with_target.index).tz_convert("Europe/Paris").tz_localize(None)
    by_wall = pd.Series(with_target[tb.TARGET].to_numpy(dtype=float), index=wall_all)
    by_wall = by_wall[~by_wall.index.duplicated(keep=False)]
    history = with_target[
        pd.to_datetime(with_target["jour"]) >= pd.Timestamp(REFERENCE_HISTORY_FIRST)
    ]
    history_wall = pd.DatetimeIndex(history.index).tz_convert("Europe/Paris").tz_localize(None)
    j7_history = pd.Series(unc.j7_point(by_wall, history_wall), index=history.index)
    j7_errors = (history[tb.TARGET] - j7_history).dropna()
    rows_wall = pd.DatetimeIndex(rows.index).tz_convert("Europe/Paris").tz_localize(None)
    j7_point = pd.Series(unc.j7_point(by_wall, rows_wall), index=rows.index)
    reference = unc.calibrate(j7_point, rows, j7_errors, history.loc[j7_errors.index], unc.group_q1)

    judged = np.asarray(q1.judged) & np.asarray(reference.judged)
    judged &= np.asarray(q1.quantiles[[str(lv) for lv in unc.LEVELS]].notna().all(axis=1))
    judged &= np.asarray(reference.quantiles.notna().all(axis=1))
    judged &= between(rows["jour"], period.evaluation_first, period.last)
    first_judged = min(rows.loc[judged, "jour"])
    if first_judged != period.evaluation_first:
        raise RuntimeError(f"premier jour jugé {first_judged}, attendu {period.evaluation_first}")
    ev = rows[judged]
    truth = truth_all[judged]
    days = ev["jour"].to_numpy()
    model_q = q1.quantiles[judged][[str(lv) for lv in unc.LEVELS]]
    reference_q = reference.quantiles[judged]
    model_metrics = interval_metrics(truth, model_q)
    reference_metrics = interval_metrics(truth, reference_q)
    loss_gap = md.paired_loss_gap(
        unc.mean_pinball(truth, reference_q),
        unc.mean_pinball(truth, model_q),
        days,
        period.evaluation_first,
    )
    if period is VALIDATION:
        stored_q1 = official["candidats_et_reference"]["Q1"]["evaluation"]
        stored_ref = official["candidats_et_reference"]["reference_j7"]["evaluation"]
        for key in ("couverture_80_pct", "couverture_95_pct", "pinball_moyen_mw"):
            check(f"Q1 {key}", model_metrics[key], stored_q1[key])
            check(f"référence J-7 {key}", reference_metrics[key], stored_ref[key])

    # Critère de MAPE : face au naïf J-7, sur les demi-heures où il est calculable.
    values = refs.compute(refs.target_series(instants), refs.forecast_series(instants), rows_wall)
    has_j7 = np.asarray(values["naif_j7"].notna())
    day_list = list(rows["jour"].to_numpy()[has_j7])
    ratio, low, high = ass.ratio_interval(
        truth_all[has_j7],
        point_all[has_j7],
        values["naif_j7"].to_numpy()[has_j7],
        day_list,
        period.first,
    )
    mape_model = float(ass.ape(truth_all[has_j7], point_all[has_j7]).mean())
    mape_j7 = float(ass.ape(truth_all[has_j7], values["naif_j7"].to_numpy()[has_j7]).mean())
    if period is VALIDATION:
        common = np.asarray(values.notna().all(axis=1))
        bilan_ratio, _, _ = ass.ratio_interval(
            truth_all[common],
            point_all[common],
            values["naif_j7"].to_numpy()[common],
            list(rows["jour"].to_numpy()[common]),
            period.first,
        )
        published_ratio = official["procedure_mensuelle"]["rapport_au_naif_j7"]
        check(
            "rapport au naïf J-7",
            round(bilan_ratio, 3),
            published_ratio["procedure_mensuelle"]["rapport"],
        )

    # Écart aux références de RTE et aux naïfs, chacune sur ses demi-heures calculables.
    category = {r.name: r.category for r in refs.REFERENCES}
    versus: dict[str, Any] = {}
    for name in values.columns:
        ok = np.asarray(values[name].notna())
        gap = md.paired_gap(
            pd.Series(truth_all[ok]),
            values[name].to_numpy()[ok],
            point_all[ok],
            pd.Series(rows["jour"].to_numpy()[ok]),
            period.first,
        )
        versus[name] = {
            "categorie": category[name],
            "demi_heures": int(ok.sum()),
            "mape_reference_pct": round(gap.simple_mape, 3),
            "mape_modele_pct": round(gap.complex_mape, 3),
            "difference_modele_moins_reference_pts": round(gap.difference, 3),
            "intervalle_95_pts": [round(gap.low, 3), round(gap.high, 3)],
        }

    # Décision d'achat : q figé, prix de référence fixe, deux prix au pas de 15 minutes.
    raw = pd.concat(
        [entsoe.parse_prices(p.read_bytes()) for p in sorted(PRICES.glob("prix-ecarts-*.bin"))]
    ).sort_index()
    grid = dec.quarter_prices(raw)
    buy = rows[between(rows["jour"], *period.purchase)].copy()
    buy["consommation"] = buy[tb.TARGET]
    buy["prevision"] = monthly[buy.index]
    q_used = frozen.PURCHASE_Q
    if period is VALIDATION:
        # Essai à blanc : q recalculé comme en v0.3 (non arrondi), qui doit redonner l'écart publié.
        base = dec.expand(buy, grid, ["consommation", "prevision"]).frame
        penalties = dec.penalties_by_sign(
            (base["consommation"] - base["prevision"]).to_numpy(),
            base[dec.LONG].to_numpy(),
            base[dec.SHORT].to_numpy(),
            REFERENCE_PRICE,
        )
        if penalties.quantile is None:
            raise RuntimeError("essai à blanc : q non défini")
        q_used = penalties.quantile
    purchase_q = unc.calibrate(
        monthly[buy.index], buy, residuals, known, unc.group_q1, levels=[q_used]
    )
    buy["achat_q"] = purchase_q.quantiles[str(q_used)]
    quarters = dec.expand(buy, grid, ["consommation", "prevision", "achat_q"]).frame
    quarters = quarters.dropna(subset=["achat_q"])

    def total_cost(column: str) -> np.ndarray:
        return dec.cost(
            quarters["consommation"].to_numpy(),
            quarters[column].to_numpy(),
            quarters[dec.LONG].to_numpy(),
            quarters[dec.SHORT].to_numpy(),
            REFERENCE_PRICE,
            SHARE,
        )

    point_cost, q_cost = total_cost("prevision"), total_cost("achat_q")
    cost_gap = md.paired_loss_gap(
        point_cost, q_cost, quarters["jour"].to_numpy(), period.purchase[0]
    )
    n = len(q_cost)
    consumed = float(dec.energy(quarters["consommation"].to_numpy(), SHARE).sum())
    difference = round(float(q_cost.sum() - point_cost.sum()), 0)
    if period is VALIDATION:
        stored_purchase = json.loads(PURCHASE.read_text(encoding="utf-8"))["resultats"]["61.1"]
        check(
            "écart de coût de l'achat au quantile q",
            difference,
            stored_purchase["difference_quantile_moins_prevision_eur"],
        )

    # Publications complémentaires (entrée 31).
    seasons = ass.season(pd.to_datetime(ev["jour"]).dt.month.tolist())
    slot = ev["demi_heure"].to_numpy(dtype=int)
    slices = [f"{3 * (s // 6):02d}h-{3 * (s // 6) + 3:02d}h" for s in slot]
    quarters_of_year = pd.to_datetime(rows["jour"]).dt.to_period("Q").astype(str).tolist()
    cycle = [
        "avant le 13/05/2026" if d < CYCLE_CHANGE else "à partir du 13/05/2026"
        for d in rows["jour"]
    ]

    # Verdicts au texte de l'ADR 0001, avec « gain démontré » et une phrase en clair (entrée 31).
    v_mape = verdict_mape(ratio)
    v_coverage = (
        "réussite"
        if unc.admissible(model_metrics["couverture_80_pct"], model_metrics["couverture_95_pct"])
        else "échec"
    )
    v_quality = (
        "réussite"
        if model_metrics["pinball_moyen_mw"] < reference_metrics["pinball_moyen_mw"]
        else "échec"
    )
    v_decision = "réussite" if q_cost.sum() < point_cost.sum() else "échec"
    shown_mape = v_mape == "réussite" and high <= 0.5
    shown_quality = v_quality == "réussite" and loss_gap.high < 0
    decision_low, decision_high = cost_gap.low * n, cost_gap.high * n
    shown_decision = v_decision == "réussite" and decision_high < 0

    result: dict[str, Any] = {
        "regle": "journal des choix, entrée 31 ; critères de l'ADR 0001",
        "periode": period.name,
        "premier_jour": str(period.first),
        "dernier_jour": str(period.last),
        "donnees": {
            "eco2mix_sha256": {p.name: sha256(p) for p in paths},
            "commit_du_script": git_commit(),
            "demi_heures_avec_consommation": len(rows),
        },
        "modeles_mensuels": trace,
        "critere_mape": {
            "demi_heures": int(has_j7.sum()),
            "mape_modele_pct": round(mape_model, 3),
            "mape_naif_j7_pct": round(mape_j7, 3),
            "rapport": round(ratio, 3),
            "intervalle_95": [round(low, 3), round(high, 3)],
            "verdict": v_mape,
            "gain_demontre": shown_mape,
            "en_clair": plain_mape(v_mape, shown_mape, mape_model, mape_j7, high),
        },
        "critere_couverture": {
            **model_metrics,
            "verdict": v_coverage,
            "en_clair": plain_coverage(
                v_coverage, model_metrics["couverture_80_pct"], model_metrics["couverture_95_pct"]
            ),
        },
        "critere_pinball": {
            "pinball_modele_mw": model_metrics["pinball_moyen_mw"],
            "pinball_reference_j7_mw": reference_metrics["pinball_moyen_mw"],
            "difference_modele_moins_reference_mw": round(loss_gap.difference, 2),
            "intervalle_95_mw": [round(loss_gap.low, 2), round(loss_gap.high, 2)],
            "verdict": v_quality,
            "gain_demontre": shown_quality,
            "en_clair": plain_quality(
                v_quality,
                shown_quality,
                model_metrics["pinball_moyen_mw"],
                reference_metrics["pinball_moyen_mw"],
            ),
        },
        "critere_decision": {
            "q": round(q_used, 4),
            "prix_de_reference_eur_mwh": REFERENCE_PRICE,
            "part_de_marche": SHARE,
            "quarts_d_heure_juges": n,
            "cout_achat_prevision_eur": round(float(point_cost.sum()), 0),
            "cout_achat_quantile_q_eur": round(float(q_cost.sum()), 0),
            "difference_quantile_moins_prevision_eur": difference,
            "difference_ic95_eur": [round(decision_low, 0), round(decision_high, 0)],
            "difference_eur_par_mwh_consomme": round(difference / consumed, 4),
            "verdict": v_decision,
            "gain_demontre": shown_decision,
            "en_clair": plain_decision(
                v_decision, shown_decision, difference, decision_low, decision_high
            ),
        },
        "information": {
            "references_de_reference_q": reference_metrics,
            "mape_par_trimestre_pct": mape_by_group(truth_all, point_all, quarters_of_year),
            "mape_avant_apres_changement_de_cycle_pct": mape_by_group(truth_all, point_all, cycle),
            "fourchette_par_saison": by_group(truth, model_q, seasons),
            "fourchette_par_tranche_3h": by_group(truth, model_q, slices),
            "ecart_aux_references": versus,
            "biais_moyen_prevision_mw": round(float((point_all - truth_all).mean()), 1),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    # Le résultat du test ne s'écrit qu'une fois ; l'essai à blanc peut être refait.
    with output.open("x" if period is TEST else "w", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"{period.name} : écrit dans {output}")


if __name__ == "__main__":
    main()
