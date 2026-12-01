"""Figure du README : erreur du modèle et des références sur l'année de test, en SVG.

Lit seulement les erreurs agrégées de l'ouverture unique du test (v1.0, ADR 0007) : aucune
série de consommation ni courbe de RTE n'est dessinée. Écrit une version pour le thème clair
et une pour le thème sombre.

La figure sépare les prévisions disponibles à midi la veille, les seules utilisables pour
acheter, de celles de RTE, publiées après midi et montrées pour comparaison. Le titre donne le
message, calculé à partir des données.

    uv run python scripts/docs/readme_figure.py
"""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

RESULTS = Path("docs/v1.0-test/data/ouverture-test.json")
OUTPUT = Path("docs/images")
# (titre du groupe, [(clé, libellé)]), dans l'ordre d'affichage.
GROUPS = (
    (
        "Disponibles à midi la veille : utilisables pour acheter",
        [
            ("modele", "day-ahead-load (ce projet)"),
            ("naif_j7", "Répéter la semaine précédente"),
            ("naif_annee_precedente", "Répéter l'an dernier, même jour"),
        ],
    ),
    (
        "Publiées après midi la veille : pour comparaison seulement",
        [
            ("rte_j1_brut", "Prévision de RTE"),
            ("rte_corrige_retard_reel", "Prévision de RTE, corrigée de son erreur récente"),
            ("rte_corrige_meme_mois_an_dernier", "Prévision de RTE, corrigée de son erreur passée"),
        ],
    ),
)
THEMES = {
    "clair": {
        "primary": "#0b0b0b",
        "secondary": "#52514e",
        "highlight": "#2a78d6",
        "context": "#86857e",
        "late": "#c4c3bd",
        "rule": "#d6d5d0",
    },
    "sombre": {
        "primary": "#f0efec",
        "secondary": "#c3c2b7",
        "highlight": "#3987e5",
        "context": "#8a8982",
        "late": "#4d4c48",
        "rule": "#3a3a38",
    },
}
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH = 820
LABEL_X = 16
BAR_X = 400
BAR_MAX = 330
ROW = 34
THICKNESS = 18
TOP = 70
GROUP_HEADER = 30
GROUP_GAP = 14


def percent(value: float) -> str:
    return f"{value:.2f}".replace(".", ",") + " %"


def bar(x: float, y: float, length: float, color: str) -> str:
    """Barre horizontale à bout arrondi (4 px), carrée contre la ligne de base."""
    r = 4
    return (
        f'<path d="M{x},{y} H{x + length - r} Q{x + length},{y} {x + length},{y + r} '
        f"V{y + THICKNESS - r} Q{x + length},{y + THICKNESS} {x + length - r},{y + THICKNESS} "
        f'H{x} Z" fill="{color}"/>'
    )


def headline(values: dict[str, float]) -> str:
    # Deux décimales : arrondi à une seule, le rapport (2,04) se lirait « 2,0 », le seuil même
    # du critère de l'ADR 0001.
    ratio = f"{values['naif_j7'] / values['modele']:.2f}".replace(".", ",")
    return (
        f"Sur une année jamais vue, à midi : {ratio} fois moins d'erreur "
        "que de répéter la semaine précédente"
    )


def svg(values: dict[str, float], theme: dict[str, str]) -> str:
    keys = [key for _, rows in GROUPS for key, _ in rows]
    scale = BAR_MAX / max(values[key] for key in keys)
    rows_count = len(keys)
    height = TOP + len(GROUPS) * (GROUP_HEADER + GROUP_GAP) + ROW * rows_count + 62
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" font-family="{FONT}" role="img" '
        f'aria-label="{escape(headline(values))}">',
        f'<text x="{LABEL_X}" y="24" font-size="15" font-weight="600" fill="{theme["primary"]}">'
        f"{escape(headline(values))}</text>",
        f'<text x="{LABEL_X}" y="46" font-size="12" fill="{theme["secondary"]}">'
        "Erreur moyenne, en pourcentage de la consommation (MAPE) : plus la barre est courte, "
        "mieux c'est.</text>",
    ]
    y = TOP
    for title, rows in GROUPS:
        late = title.startswith("Publiées")
        parts.append(
            f'<text x="{LABEL_X}" y="{y + 18}" font-size="12" font-weight="600" '
            f'fill="{theme["secondary"]}">{escape(title.upper())}</text>'
        )
        y += GROUP_HEADER
        top_of_group = y
        for key, label in rows:
            mid = y + THICKNESS / 2 + 4
            is_model = key == "modele"
            weight = "600" if is_model else "400"
            color = theme["highlight"] if is_model else theme["late" if late else "context"]
            length = values[key] * scale
            parts += [
                f'<text x="{LABEL_X}" y="{mid}" font-size="13" font-weight="{weight}" '
                f'fill="{theme["primary"]}">{escape(label)}</text>',
                bar(BAR_X, y, length, color),
                f'<text x="{BAR_X + length + 8}" y="{mid}" font-size="13" font-weight="{weight}" '
                f'fill="{theme["primary"]}">{percent(values[key])}</text>',
            ]
            y += ROW
        parts.append(
            f'<line x1="{BAR_X}" y1="{top_of_group - 4}" x2="{BAR_X}" '
            f'y2="{y - ROW + THICKNESS + 4}" stroke="{theme["rule"]}" stroke-width="1"/>'
        )
        y += GROUP_GAP
    parts += [
        f'<text x="{LABEL_X}" y="{height - 42}" font-size="11" fill="{theme["secondary"]}">'
        "Année de test, du 01/09/2025 au 31/08/2026, ouverte une seule fois le 01/12/2026. "
        "La prévision de RTE arrive trop tard pour décider.</text>",
        f'<text x="{LABEL_X}" y="{height - 26}" font-size="11" fill="{theme["secondary"]}">'
        "Météo prévue rejouée après coup sur environ 8 mois sur 12 : "
        "avantage possible pour ce projet.</text>",
        f'<text x="{LABEL_X}" y="{height - 10}" font-size="11" fill="{theme["secondary"]}">'
        "Source : calculs du projet à partir d'éCO2mix (RTE, via ODRÉ). "
        "Erreurs agrégées seulement, aucune courbe de RTE.</text>",
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def main() -> None:
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    gaps = result["information"]["ecart_aux_references"]
    values = {key: float(v["mape_reference_pct"]) for key, v in gaps.items()}
    # Même chiffre que le critère de précision de l'ADR 0001 (3,14 %).
    values["modele"] = float(result["critere_mape"]["mape_modele_pct"])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = OUTPUT / f"mape-test-{name}.svg"
        path.write_text(svg(values, theme), encoding="utf-8", newline="\n")
        print(f"écrit : {path}")


if __name__ == "__main__":
    main()
