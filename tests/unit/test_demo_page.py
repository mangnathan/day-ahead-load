"""Page de démonstration (entrée 30) : contenu, sécurité, honnêteté."""

from __future__ import annotations

import re
from typing import Any

from day_ahead_load import demo_page

VALIDATION = demo_page.Validation(model=2.67, naive_week=6.04)
TRAP = '<script>alert("x")</script>'


def forecast(
    day: str = "2026-12-01", status: str = "à l'heure", run: str = "123"
) -> dict[str, Any]:
    rows = []
    for k in range(48):
        hour, minute = divmod(k * 30, 60)
        central = 60_000.0 + 300.0 * k
        rows.append(
            {
                "heure_paris": f"{day} {hour:02d}:{minute:02d} +0100",
                "prevision_mw": central,
                "quantiles_mw": {
                    "0.025": central - 3_000,
                    "0.1": central - 2_000,
                    "0.5": central,
                    "0.9": central + 2_000,
                    "0.975": central + 3_000,
                },
                "achat_au_quantile_q_mw": central - 100,
            }
        )
    return {
        "contenu": {"jour_livre": day, "demi_heures": rows},
        "execution": {
            "workflow_run_id": run,
            "fin_de_l_etape_de_prevision_utc": "2026-11-30T10:42:24Z",
            "statut": status,
        },
    }


def test_the_page_shows_the_latest_forecast_and_the_volume_for_a_one_percent_supplier() -> None:
    html = demo_page.page([forecast("2026-11-30"), forecast("2026-12-01")], [], VALIDATION, [])
    assert "mardi 1er décembre 2026" in html
    # 48 demi-heures, centrale moyenne 67 050 MW moins 100 : achat = 67 050 - 100 = 66 950 MW
    # moyens sur 24 h, soit 1 606 800 MWh pour la France, 16 068 MWh à 1 %.
    assert "16 068 MWh" in html
    assert "2,3 fois moins" in html
    assert html.count("preuve GitHub") == 2


def test_values_from_files_are_escaped_and_the_page_has_no_script() -> None:
    absence = {"jour_livre": "2026-12-02", "cause": TRAP, "execution": {"workflow_run_id": "9"}}
    html = demo_page.page([forecast(status=TRAP)], [absence], VALIDATION, [])
    assert "<script" not in html.lower()
    assert "&lt;script&gt;" in html
    assert 'http-equiv="Content-Security-Policy"' in html
    assert "default-src &#x27;none&#x27;" in html


def test_a_non_numeric_run_id_is_never_turned_into_a_link() -> None:
    html = demo_page.page([forecast(run="javascript:alert(1)")], [], VALIDATION, [])
    assert "javascript:" not in html
    assert "preuve GitHub" not in html


def test_an_absence_is_shown_instead_of_a_forecast_when_it_is_the_latest() -> None:
    absence = {"jour_livre": "2026-12-02", "cause": "niveau manquant", "execution": {}}
    html = demo_page.page([forecast("2026-12-01")], [absence], VALIDATION, [])
    assert "Pas de prévision pour le mercredi 2 décembre 2026" in html
    assert "niveau manquant" in html
    assert "Pic attendu" not in html


def test_the_monthly_table_says_when_nothing_is_measured_yet() -> None:
    html = demo_page.page([forecast()], [], VALIDATION, [])
    assert "Pas encore de mois mesuré en conditions réelles" in html
    months = [demo_page.MonthRow("2026-12", 2.9, 6.1, 2.6)]
    html = demo_page.page([forecast()], [], VALIDATION, months)
    assert "2,90 %" in html and "Prévision de RTE, publiée après midi" in html


def test_external_links_do_not_leak_the_page_and_the_style_is_a_separate_file() -> None:
    files = demo_page.site([forecast()], [], VALIDATION, [])
    html = files["index.html"]
    for link in re.findall(r"<a [^>]*>", html):
        assert 'rel="noopener noreferrer"' in link
    assert ' style="' not in html  # la politique de sécurité n'autorise aucun style en ligne
    assert set(files) == {"index.html", "style.css", ".nojekyll"}
