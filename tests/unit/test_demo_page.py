"""Page de démonstration (entrée 30) : contenu, sécurité, honnêteté."""

from __future__ import annotations

import re
from datetime import date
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


TEST_RESULT = demo_page.TestResult(
    model=3.14, naive_week=6.421, winter_80=44.05, summer_80=55.28, purchase_cost_per_mwh=0.1338
)


def test_the_page_shows_the_latest_forecast_and_its_history() -> None:
    html = demo_page.page([forecast("2026-11-30"), forecast("2026-12-01")], [], VALIDATION, [])
    assert "mardi 1er décembre 2026" in html
    assert "2,3 fois moins" in html
    assert html.count("fiche d'exécution") == 2


def test_a_day_with_a_proof_file_links_to_its_locked_release() -> None:
    proofs = demo_page.proof_days(["2026-12-01.json.ots"])
    html = demo_page.page(
        [forecast("2026-11-30"), forecast("2026-12-01")], [], VALIDATION, [], proofs=proofs
    )
    release = f"{demo_page.REPOSITORY}/releases/tag/preuve-2026-12-01"
    assert f'href="{release}"' in html
    assert html.count("preuve durable") == 1
    # Le jour sans fichier de preuve garde sa fiche d'exécution.
    assert html.count("fiche d'exécution") == 1
    assert "/releases/tag/preuve-2026-11-30" not in html


def test_an_absence_with_a_proof_file_also_links_to_its_release() -> None:
    absence = {"jour_livre": "2026-12-02", "cause": "niveau manquant", "execution": {}}
    proofs = demo_page.proof_days(["2026-12-02.json.ots"])
    html = demo_page.page([forecast("2026-12-01")], [absence], VALIDATION, [], proofs=proofs)
    assert "/releases/tag/preuve-2026-12-02" in html


def test_only_well_formed_proof_file_names_count_as_proof_days() -> None:
    names = [
        "2026-12-01.json.ots",
        "2026-13-01.json.ots",
        "2026-12-1.json.ots",
        '"><script>.json.ots',
        "2026-12-03.json",
        "README.md",
    ]
    assert demo_page.proof_days(names) == frozenset({date(2026, 12, 1)})


def test_the_page_says_the_chain_starts_alone_with_two_proofs() -> None:
    html = demo_page.page([forecast()], [], VALIDATION, [])
    assert "La chaîne démarre seule chaque jour." in html
    assert "inscription dans la chaîne Bitcoin, par le service OpenTimestamps" in html
    assert "lancées à la main" not in html


def test_the_page_says_what_the_project_is_and_links_to_the_readme() -> None:
    for html in (
        demo_page.page([forecast()], [], VALIDATION, []),
        demo_page.page(
            [],
            [{"jour_livre": "2026-12-02", "cause": "niveau manquant", "execution": {}}],
            VALIDATION,
            [],
        ),
    ):
        assert "Un projet personnel prévoit ici la consommation électrique française" in html
        assert f'<a href="{demo_page.REPOSITORY}#readme" rel="noopener noreferrer">' in html
        assert "Comment ça marche" in html
    assert "Un fournisseur doit acheter son énergie la veille avant midi" not in html


def test_the_history_shows_seven_days_and_folds_the_older_ones() -> None:
    days = [forecast(f"2026-12-{d:02d}", run=str(d)) for d in range(1, 10)]
    html = demo_page.page(days, [], VALIDATION, [])
    visible, folded = html.split("<details>", 1)
    assert visible.count("fiche d'exécution") == 7
    assert "<summary>Les 2 jours précédents</summary>" in folded
    assert folded.split("</details>", 1)[0].count("fiche d'exécution") == 2
    # Les plus récents d'abord : le 09/12 est visible, le 01/12 replié.
    assert "/actions/runs/9" in visible and '/actions/runs/1"' in folded


def test_seven_days_or_fewer_need_no_folded_block() -> None:
    days = [forecast(f"2026-12-{d:02d}") for d in range(1, 8)]
    html = demo_page.page(days, [], VALIDATION, [])
    assert "<details>" not in html
    assert html.count("fiche d'exécution") == 7


def test_after_the_test_the_page_shows_no_purchase_volume_and_says_why() -> None:
    html = demo_page.page([forecast()], [], VALIDATION, [], TEST_RESULT)
    assert "MWh</b>" not in html and "À acheter" not in html
    # Entrée 35 : plus d'encadré, la règle d'achat abandonnée est une ligne de « À savoir ».
    assert "Et la décision d'achat" not in html and 'class="warn"' not in html
    know = html.split("<h2>À savoir</h2>", 1)[1]
    assert "Une règle d'achat tirée de la fourchette a été essayée puis abandonnée" in know
    assert "environ 0,13 € par MWh consommé, chiffre indicatif" in know
    assert "que 44 % du temps sur l'année de test ; en été, 55 %" in html
    assert "<b>3,14 %</b>, 2,04 fois moins" in html
    assert "jugé une seule fois sur l'année suivante" in html
    assert "n'a pas encore été jugé" not in html
    assert "<li><li>" not in html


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
    assert "fiche d'exécution" not in html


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
