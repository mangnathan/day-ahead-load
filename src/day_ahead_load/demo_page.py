"""Page de démonstration de la chaîne quotidienne (journal des choix, entrée 30).

Construit un site fixe (HTML, CSS, SVG en ligne, aucun JavaScript) à partir des fichiers de la
branche `donnees/previsions` : la dernière prévision et sa fourchette, l'historique des
prévisions et absences avec le lien vers leur preuve (entrée 34), et la fiabilité. Depuis
l'ouverture du test (ADR 0007), la page n'affiche plus de volume d'achat : la règle d'achat a
coûté plus cher sur l'année de test, et la page le dit, avec la couverture réelle de la
fourchette en hiver et en été.

Sécurité : chaque valeur venue d'un fichier est échappée ; un identifiant d'exécution n'est
mis en lien que s'il est fait de chiffres, et un jour de preuve que s'il est une date valide ;
la politique de sécurité du contenu n'autorise que la feuille de style de la page. Aucune
série de RTE, aucune donnée de la période de test.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
REPOSITORY = "https://github.com/mangnathan/day-ahead-load"
DATA_BRANCH = f"{REPOSITORY}/tree/donnees/previsions"
README = f"{REPOSITORY}#readme"
HALF_HOUR_H = 0.5
RECENT_DAYS = 7
CSP = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MONTHS = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)


@dataclass(frozen=True)
class Validation:
    """Erreurs moyennes (MAPE, %) mesurées sur la validation, déjà publiées."""

    model: float
    naive_week: float


@dataclass(frozen=True)
class TestResult:
    """Résultats de l'ouverture unique du test (ADR 0007), lus dans son fichier de résultat."""

    model: float  # MAPE du modèle, %
    naive_week: float  # MAPE de « répéter la semaine précédente », mêmes demi-heures, %
    winter_80: float  # couverture de l'intervalle à 80 % en hiver, %
    summer_80: float  # couverture de l'intervalle à 80 % en été, %
    purchase_cost_per_mwh: float  # surcoût de la règle d'achat, € par MWh consommé


@dataclass(frozen=True)
class MonthRow:
    """Erreurs moyennes (MAPE, %) d'un mois en conditions réelles, mêmes demi-heures."""

    month: str  # AAAA-MM
    model: float
    naive_week: float
    rte_after_noon: float


def e(value: object) -> str:
    """Échappe toute valeur insérée dans la page, texte comme attribut."""
    return html.escape(str(value), quote=True)


def number(value: float, digits: int = 1) -> str:
    text = f"{value:,.{digits}f}"
    return text.replace(",", " ").replace(".", ",")


def long_date(day: date) -> str:
    first = "1er" if day.day == 1 else str(day.day)
    return f"{WEEKDAYS[day.weekday()]} {first} {MONTHS[day.month - 1]} {day.year}"


def paris_time(utc_text: str) -> datetime:
    return datetime.fromisoformat(utc_text.replace("Z", "+00:00")).astimezone(PARIS)


def short_paris(utc_text: str) -> str:
    """Date et heure de Paris, arrondies à la minute la plus proche, comme dans le rapport."""
    moment = paris_time(utc_text) + timedelta(seconds=30)
    return f"{moment:%d/%m}, {moment.hour} h {moment.minute:02d}"


def signed(value: int) -> str:
    """Entier signé avec le vrai signe moins."""
    return f"+{value}" if value > 0 else f"−{-value}" if value < 0 else "0"


def proof_link(day: date, run_id: object, proofs: frozenset[date]) -> str:
    """Lien de preuve d'un jour livré (entrée 34).

    Un jour qui a son fichier de preuve OpenTimestamps mène à sa publication verrouillée, qui
    dure ; sinon à la fiche de l'exécution, que GitHub efface après 90 jours, et seulement pour
    un identifiant fait de chiffres.
    """
    if day in proofs:
        return (
            f'<a href="{e(REPOSITORY)}/releases/tag/preuve-{day.isoformat()}" '
            'rel="noopener noreferrer">preuve durable</a>'
        )
    text = str(run_id or "")
    if not text.isdigit():
        return "—"
    return (
        f'<a href="{e(REPOSITORY)}/actions/runs/{text}" '
        'rel="noopener noreferrer">fiche d\'exécution</a>'
    )


def proof_days(names: list[str]) -> frozenset[date]:
    """Jours qui ont un fichier de preuve, d'après les noms `AAAA-MM-JJ.json.ots`.

    Un nom qui n'a pas la forme d'une date valide est ignoré : il ne devient jamais un lien.
    """
    days = set()
    for name in names:
        stem = name.removesuffix(".json.ots")
        if stem == name or len(stem) != 10:
            continue
        try:
            days.add(date.fromisoformat(stem))
        except ValueError:
            continue
    return frozenset(days)


def margin_minutes(day: date, finished_utc: str) -> int:
    """Minutes entre la fin du calcul et midi, heure de Paris, la veille du jour prévu."""
    noon_before = datetime.combine(day - timedelta(days=1), time(12), PARIS)
    return round((noon_before - paris_time(finished_utc)).total_seconds() / 60)


def chart(rows: list[dict[str, Any]]) -> str:
    """Courbe des demi-heures avec les intervalles à 80 % et 95 %, en SVG."""
    width, height, left, right, top, bottom = 760, 300, 56, 16, 24, 34
    central = [r["prevision_mw"] / 1000 for r in rows]
    q = {k: [r["quantiles_mw"][k] / 1000 for r in rows] for k in ("0.025", "0.1", "0.9", "0.975")}
    low, high = min(q["0.025"]) - 1, max(q["0.975"]) + 1
    count = len(rows)

    def x(i: int) -> float:
        return left + i * (width - left - right) / (count - 1)

    def y(v: float) -> float:
        return float(top + (high - v) * (height - top - bottom) / (high - low))

    def band(lower: str, upper: str) -> str:
        up = [f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(q[upper])]
        down = [f"{x(i):.1f},{y(v):.1f}" for i, v in reversed(list(enumerate(q[lower])))]
        return " ".join(up + down)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" class="chart" role="img" '
        'aria-label="Prévision de la consommation, demi-heure par demi-heure, avec sa fourchette">'
    ]
    step = 2
    for v in range(int(low // step + 1) * step, int(high) + 1, step):
        parts.append(
            f'<line x1="{left}" x2="{width - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
            'class="grid"/>'
            f'<text x="{left - 8}" y="{y(v) + 4:.1f}" class="axis" text-anchor="end">{v}</text>'
        )
    parts += [
        f'<polygon points="{band("0.025", "0.975")}" class="b95"/>',
        f'<polygon points="{band("0.1", "0.9")}" class="b80"/>',
        '<polyline points="'
        + " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(central))
        + '" class="central"/>',
    ]
    peak = max(range(count), key=lambda i: central[i])
    hour = e(rows[peak]["heure_paris"][11:16])
    parts += [
        f'<circle cx="{x(peak):.1f}" cy="{y(central[peak]):.1f}" r="4" class="dot"/>',
        f'<text x="{x(peak) - 8:.1f}" y="{max(y(q["0.975"][peak]) - 8, 14):.1f}" class="note" '
        f'text-anchor="end">Pic : {number(central[peak])} GW à {hour}</text>',
    ]
    for i in range(0, count, 6):
        parts.append(
            f'<text x="{x(i):.1f}" y="{height - 12}" class="axis" text-anchor="middle">'
            f"{e(rows[i]['heure_paris'][11:13])} h</text>"
        )
    parts.append(f'<text x="{left - 44}" y="{top - 8}" class="axis">GW</text></svg>')
    return "".join(parts)


def summary(content: dict[str, Any]) -> dict[str, Any]:
    rows = content["demi_heures"]
    central = [r["prevision_mw"] for r in rows]
    peak = max(range(len(rows)), key=lambda i: central[i])
    low = min(range(len(rows)), key=lambda i: central[i])
    return {
        "peak": central[peak] / 1000,
        "peak_hour": rows[peak]["heure_paris"][11:16],
        "peak_low": rows[peak]["quantiles_mw"]["0.1"] / 1000,
        "peak_high": rows[peak]["quantiles_mw"]["0.9"] / 1000,
        "low": central[low] / 1000,
        "low_hour": rows[low]["heure_paris"][11:16],
        "energy_twh": sum(central) * HALF_HOUR_H / 1e6,
    }


def history(
    forecasts: list[dict[str, Any]],
    absences: list[dict[str, Any]],
    proofs: frozenset[date] = frozenset(),
) -> str:
    items: list[tuple[str, str]] = []
    for record in forecasts:
        day = date.fromisoformat(record["contenu"]["jour_livre"])
        run = record["execution"]
        finished = run["fin_de_l_etape_de_prevision_utc"]
        status = str(run.get("statut", ""))
        css = "ok" if status.startswith("à") else "late"
        minutes = margin_minutes(day, finished)
        items.append(
            (
                day.isoformat(),
                f"<tr><td>{day:%d/%m}</td><td>{e(short_paris(finished))}</td>"
                f'<td><span class="pill {css}">{e(status)}</span></td>'
                f"<td>{signed(minutes)} min</td>"
                f"<td>{proof_link(day, run.get('workflow_run_id'), proofs)}</td></tr>",
            )
        )
    for absence in absences:
        day = date.fromisoformat(absence["jour_livre"])
        run_id = absence.get("execution", {}).get("workflow_run_id")
        items.append(
            (
                day.isoformat(),
                f"<tr><td>{day:%d/%m}</td><td>—</td>"
                f'<td><span class="pill absent">absence</span></td>'
                f"<td>{e(absence.get('cause', ''))}</td>"
                f"<td>{proof_link(day, run_id, proofs)}</td></tr>",
            )
        )
    ordered = [row for _, row in sorted(items, reverse=True)]
    header = (
        "<tr><th>Jour prévu</th><th>Publiée le</th><th>Statut</th>"
        "<th>Marge avant midi</th><th>Preuve</th></tr>"
    )
    recent = "".join(ordered[:RECENT_DAYS])
    table = f'<div class="scroll"><table>{header}{recent}</table></div>'
    older = ordered[RECENT_DAYS:]
    if not older:
        return table
    # Entrée 35 : les jours plus anciens restent sur la page, avec leur preuve, mais repliés.
    return (
        f"{table}<details><summary>Les {len(older)} jours précédents</summary>"
        f'<div class="scroll"><table>{header}{"".join(older)}</table></div></details>'
    )


def months_table(months: list[MonthRow]) -> str:
    if not months:
        return (
            '<p class="muted">Pas encore de mois mesuré en conditions réelles : il faut '
            "attendre que RTE publie la consommation validée de ces jours, plusieurs mois "
            "après.</p>"
        )
    rows = "".join(
        f"<tr><td>{e(m.month)}</td><td><b>{number(m.model, 2)} %</b></td>"
        f"<td>{number(m.naive_week, 2)} %</td><td>{number(m.rte_after_noon, 2)} %</td></tr>"
        for m in months
    )
    return (
        '<div class="scroll"><table><tr><th>Mois</th><th>Ce projet</th>'
        "<th>Répéter la semaine précédente</th>"
        f"<th>Prévision de RTE, publiée après midi</th></tr>{rows}</table></div>"
    )


def latest(
    forecasts: list[dict[str, Any]], absences: list[dict[str, Any]]
) -> tuple[str, dict[str, Any]]:
    """La dernière publication : (« prevision » | « absence », fichier)."""
    best_forecast = max(forecasts, key=lambda r: r["contenu"]["jour_livre"], default=None)
    best_absence = max(absences, key=lambda r: r["jour_livre"], default=None)
    if best_forecast is None and best_absence is None:
        raise ValueError("aucune prévision ni absence à publier")
    if best_absence is not None and (
        best_forecast is None or best_absence["jour_livre"] > best_forecast["contenu"]["jour_livre"]
    ):
        return "absence", best_absence
    if best_forecast is None:  # impossible ici, mais rend le type explicite
        raise ValueError("aucune prévision à publier")
    return "prevision", best_forecast


def page(
    forecasts: list[dict[str, Any]],
    absences: list[dict[str, Any]],
    validation: Validation,
    months: list[MonthRow],
    test: TestResult | None = None,
    proofs: frozenset[date] = frozenset(),
) -> str:
    kind, record = latest(forecasts, absences)
    if kind == "absence":
        day = date.fromisoformat(record["jour_livre"])
        head = (
            f'<p class="warn">Pas de prévision pour le {e(long_date(day))} : '
            f"{e(record.get('cause', 'cause non précisée'))}. La chaîne n'invente jamais une "
            "valeur manquante.</p>"
        )
        body = ""
    else:
        content = record["contenu"]
        day = date.fromisoformat(content["jour_livre"])
        s = summary(content)
        # Arrondie à la minute la plus proche, comme dans l'historique et le rapport.
        published = paris_time(record["execution"]["fin_de_l_etape_de_prevision_utc"])
        published += timedelta(seconds=30)
        first = "1er" if published.day == 1 else str(published.day)
        status = e(record["execution"].get("statut", ""))
        head = (
            f'<p class="sub">Prévision du <b>{e(long_date(day))}</b>, publiée le '
            f"{first} {MONTHS[published.month - 1]} à {published.hour} h "
            f"{published.minute:02d} ({status}).</p>"
        )
        coverage_note = (
            ""
            if test is None
            else '<p class="muted">En hiver, la fourchette à 80 % n\'a contenu la consommation '
            f"que {number(test.winter_80, 0)} % du temps sur l'année de test ; en été, "
            f"{number(test.summer_80, 0)} %.</p>"
        )
        body = (
            '<div class="cards">'
            f'<div class="card"><span>Pic attendu</span><b>{number(s["peak"])} GW</b>'
            f"<span>à {e(s['peak_hour'])}, entre {number(s['peak_low'])} et "
            f"{number(s['peak_high'])} GW 8 fois sur 10</span></div>"
            f'<div class="card"><span>Creux attendu</span><b>{number(s["low"])} GW</b>'
            f"<span>à {e(s['low_hour'])}</span></div>"
            f'<div class="card"><span>Énergie sur la journée</span>'
            f"<b>{number(s['energy_twh'], 2)} TWh</b><span>France entière</span></div>"
            "</div>"
            "<h2>La courbe de la journée, demi-heure par demi-heure</h2>"
            f"{chart(content['demi_heures'])}"
            '<p class="legend"><span class="sw sw-line"></span>prévision centrale'
            '<span class="sw sw-80"></span>8 cas sur 10'
            '<span class="sw sw-95"></span>19 cas sur 20</p>'
            f"{coverage_note}"
        )
    ratio = number(validation.naive_week / validation.model, 1)
    tested = (
        ""
        if test is None
        else "<p>Sur une année jamais vue pendant la mise au point (septembre 2025 à août 2026), "
        f"l'erreur moyenne est de <b>{number(test.model, 2)} %</b>, "
        f"{number(test.naive_week / test.model, 2)} fois moins que de répéter la semaine "
        "précédente. Pendant la mise au point (mars 2024 à août 2025), elle était de "
        f"{number(validation.model, 2)} %, {ratio} fois moins.</p>"
    )
    reliability = (
        "<h2>Peut-on s'y fier ?</h2>"
        + (
            tested
            or "<p>Sur 17 mois de données passées (mars 2024 à août 2025), l'erreur moyenne est "
            f"de <b>{number(validation.model, 2)} %</b>, {ratio} fois moins que de répéter la "
            "semaine précédente.</p>"
        )
        + "<p>Chaque jour, l'heure de publication est enregistrée par GitHub et ne peut pas être "
        "modifiée après coup.</p>"
        f"{history(forecasts, absences, proofs)}"
        '<p class="muted">La chaîne démarre seule chaque jour. Chaque prévision a deux preuves '
        "de son heure : une copie déposée sur GitHub qui ne peut plus être modifiée, et une "
        "inscription dans la chaîne Bitcoin, par le service OpenTimestamps.</p>"
        "<h3>En conditions réelles, mois par mois</h3>"
        f"{months_table(months)}"
    )
    return (
        "<!doctype html>\n"
        '<html lang="fr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="{e(CSP)}">'
        '<meta name="referrer" content="no-referrer">'
        "<title>Prévision de consommation du lendemain</title>"
        '<link rel="stylesheet" href="style.css"></head><body><main>'
        "<h1>Consommation électrique de la France demain</h1>"
        "<p>Un projet personnel prévoit ici la consommation électrique française du lendemain "
        "avec les seules données disponibles à midi la veille, l'heure où un fournisseur doit "
        f'acheter son énergie. <a href="{e(README)}" rel="noopener noreferrer">Comment ça '
        "marche</a></p>"
        f"{head}{body}{reliability}"
        "<h2>À savoir</h2><ul>"
        "<li>Ce sont des prévisions produites par ce projet, pas des données de RTE.</li>"
        + (
            "<li>Le modèle a été mis au point jusqu'au 31/08/2025 et n'a pas encore été jugé "
            "sur l'année réservée à son évaluation finale.</li>"
            if test is None
            else "<li>Le modèle a été mis au point jusqu'au 31/08/2025, puis jugé une seule "
            "fois sur l'année suivante, jamais utilisée pour le régler : deux objectifs sur "
            "quatre atteints.</li>"
            "<li>Une règle d'achat tirée de la fourchette a été essayée puis abandonnée : sur "
            "l'année de test, elle a coûté plus cher qu'acheter la prévision centrale (environ "
            f"{number(test.purchase_cost_per_mwh, 2)} € par MWh consommé, chiffre "
            "indicatif).</li>"
        )
        + "<li>Le portefeuille est la France entière : un vrai portefeuille de clients varie "
        "davantage.</li></ul>"
        "<footer>Projet personnel, code ouvert sous licence MIT : "
        f'<a href="{e(REPOSITORY)}" rel="noopener noreferrer">day-ahead-load</a> · '
        f'<a href="{e(DATA_BRANCH)}" rel="noopener noreferrer">toutes les prévisions</a> · '
        "Données : éCO2mix (RTE, via ODRÉ, Licence Ouverte 2.0), "
        '<a href="https://open-meteo.com/" rel="noopener noreferrer">Weather data by '
        "Open-Meteo.com</a> (ECMWF, CC BY 4.0). Aucun cookie, aucune mesure d'audience."
        "</footer></main></body></html>\n"
    )


STYLE = """:root { --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --card:#f6f8fa; --line:#d0d7de;
  --blue:#2a78d6; --b80:rgba(42,120,214,.30); --b95:rgba(42,120,214,.13);
  --ok:#1a7f37; --late:#bc4c00; --absent:#6e7781; --warn-bg:#fff8c5; --warn-line:#d4a72c; }
@media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1;
  --card:#161b22; --line:#30363d; --blue:#4493f8; --b80:rgba(68,147,248,.35);
  --b95:rgba(68,147,248,.15); --warn-bg:#272115; --warn-line:#9e6a03; } }
body { margin:0; background:var(--bg); color:var(--fg);
  font:15px/1.5 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif; }
main { max-width:820px; margin:0 auto; padding:24px 16px 40px; }
h1 { font-size:24px; margin:0 0 4px; } h2 { font-size:17px; margin:28px 0 8px; }
h3 { font-size:15px; margin:20px 0 6px; }
.sub, .muted, .legend { color:var(--muted); } .muted, .legend { font-size:13px; }
.cards { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }
@media (max-width:640px) { .cards { grid-template-columns:repeat(2,1fr); } }
.card { background:var(--card); border:1px solid var(--line); border-radius:8px;
  padding:10px 12px; }
.card b { display:block; font-size:20px; } .card span { color:var(--muted); font-size:13px; }
.chart { width:100%; height:auto; }
.grid { stroke:var(--line); stroke-width:1; } .axis { fill:var(--muted); font-size:11px; }
.b95 { fill:var(--b95); } .b80 { fill:var(--b80); }
.central { fill:none; stroke:var(--blue); stroke-width:2.2; } .dot { fill:var(--blue); }
.note { fill:var(--fg); font-size:12px; font-weight:600; }
.sw { display:inline-block; width:22px; height:10px; border-radius:2px;
  vertical-align:middle; margin:0 4px 0 12px; }
.sw-line { background:var(--blue); height:3px; } .sw-80 { background:var(--b80); }
.sw-95 { background:var(--b95); }
.warn { border-left:4px solid var(--warn-line); background:var(--warn-bg); padding:8px 12px;
  border-radius:4px; font-size:14px; }
.scroll { overflow-x:auto; }
table { border-collapse:collapse; width:100%; font-size:14px; }
td { white-space:nowrap; }
h1, p, li { overflow-wrap:anywhere; }
td, th { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); }
th { color:var(--muted); font-weight:600; font-size:13px; }
.pill { padding:1px 8px; border-radius:10px; font-size:12px; color:#fff; white-space:nowrap; }
.ok { background:var(--ok); } .late { background:var(--late); }
.absent { background:var(--absent); }
a { color:var(--blue); }
details { margin-top:8px; } summary { cursor:pointer; color:var(--blue); font-size:14px; }
footer { color:var(--muted); font-size:12px; margin-top:28px; border-top:1px solid var(--line);
  padding-top:10px; }
"""


def site(
    forecasts: list[dict[str, Any]],
    absences: list[dict[str, Any]],
    validation: Validation,
    months: list[MonthRow],
    test: TestResult | None = None,
    proofs: frozenset[date] = frozenset(),
) -> dict[str, str]:
    """Fichiers du site : nom -> contenu."""
    return {
        "index.html": page(forecasts, absences, validation, months, test, proofs),
        "style.css": STYLE,
        ".nojekyll": "",
    }
