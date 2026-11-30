"""Schéma « Comment ça marche » du README, en SVG.

Une image fixe plutôt qu'un diagramme Mermaid : GitHub dessine Mermaid avec un script chargé à
part, qui peut ne pas se charger chez un visiteur (bloqueur, réseau filtrant). Écrit une version
pour le thème clair et une pour le thème sombre.

    uv run python scripts/docs/readme_diagram.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

OUTPUT = Path("docs/images")
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
HEIGHT_BOX = 56
WIDTH = 920
HEIGHT = 256
THEMES = {
    "clair": {
        "fill": "#f6f8fa",
        "stroke": "#d0d7de",
        "text": "#1f2328",
        "muted": "#59636e",
        "arrow": "#818b98",
    },
    "sombre": {
        "fill": "#161b22",
        "stroke": "#3d444d",
        "text": "#e6edf3",
        "muted": "#9198a1",
        "arrow": "#8b949e",
    },
}


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    width: float
    title: str
    detail: str

    @property
    def right(self) -> tuple[float, float]:
        return self.x + self.width, self.y + HEIGHT_BOX / 2

    @property
    def left(self) -> tuple[float, float]:
        return self.x, self.y + HEIGHT_BOX / 2


BOXES = {
    "eco2mix": Box(16, 20, 190, "éCO2mix", "consommation publiée"),
    "era5": Box(16, 100, 190, "ERA5", "météo observée"),
    "ecmwf": Box(16, 180, 190, "ECMWF 00 UTC, la veille", "météo prévue"),
    "table": Box(372, 100, 176, "Table à la demi-heure", "calendrier, niveau récent"),
    "model": Box(584, 100, 116, "LightGBM", "14 variables"),
    "forecast": Box(736, 100, 168, "48 demi-heures", "prévision, fourchette, achat"),
}
# (départ, arrivée, étiquette au-dessus de la flèche)
EDGES = (
    ("eco2mix", "table", ""),
    ("era5", "table", "entraînement"),
    ("ecmwf", "table", "validation, test,|production"),
    ("table", "model", ""),
    ("model", "forecast", ""),
)
ELBOW_X = 330


def box(b: Box, theme: dict[str, str]) -> str:
    cx = b.x + b.width / 2
    return (
        f'<rect x="{b.x}" y="{b.y}" width="{b.width}" height="{HEIGHT_BOX}" rx="8" '
        f'fill="{theme["fill"]}" stroke="{theme["stroke"]}"/>'
        f'<text x="{cx}" y="{b.y + 24}" text-anchor="middle" font-size="13" font-weight="600" '
        f'fill="{theme["text"]}">{escape(b.title)}</text>'
        f'<text x="{cx}" y="{b.y + 42}" text-anchor="middle" font-size="12" '
        f'fill="{theme["muted"]}">{escape(b.detail)}</text>'
    )


def edge(start: Box, end: Box, label: str, theme: dict[str, str]) -> str:
    (x1, y1), (x2, y2) = start.right, end.left
    # Les sources hors de l'axe de la table la rejoignent par un coude commun.
    elbow = "" if y1 == y2 else f" H{ELBOW_X} V{y2}"
    path = f"M{x1},{y1}{elbow} H{x2 - 2}"
    parts = [
        f'<path d="{path}" fill="none" stroke="{theme["arrow"]}" stroke-width="1.5" '
        'marker-end="url(#fleche)"/>'
    ]
    for i, line in enumerate(label.split("|") if label else []):
        parts.append(
            f'<text x="{x1 + 8}" y="{y1 - 8 + 13 * i - 13 * (label.count("|"))}" '
            f'font-size="11" fill="{theme["muted"]}">{escape(line)}</text>'
        )
    return "".join(parts)


def svg(theme: dict[str, str]) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="{FONT}" role="img" '
        "aria-label=\"Schéma : éCO2mix, ERA5 pour l'entraînement et ECMWF de la veille pour "
        "la validation, le test et la production alimentent la table à la demi-heure, puis "
        "LightGBM, qui prévoit à midi la veille les 48 demi-heures du lendemain, avec leur "
        'fourchette et le volume à acheter">',
        f'<defs><marker id="fleche" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" '
        f'fill="{theme["arrow"]}"/></marker></defs>',
    ]
    parts += [edge(BOXES[a], BOXES[b], label, theme) for a, b, label in EDGES]
    parts += [box(b, theme) for b in BOXES.values()]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = OUTPUT / f"schema-{name}.svg"
        path.write_text(svg(theme), encoding="utf-8", newline="\n")
        print(f"écrit : {path}")


if __name__ == "__main__":
    main()
