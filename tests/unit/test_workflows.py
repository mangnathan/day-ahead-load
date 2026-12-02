"""Règles de sécurité des workflows GitHub, vérifiées sur le texte des fichiers.

- aucune action n'est référencée par une étiquette, qui peut être déplacée : seulement par SHA ;
- aucun checkout ne garde le jeton dans `.git` : il n'est fourni qu'à l'étape qui pousse ;
- aucun déclencheur `pull_request_target`, qui donne des droits d'écriture à du code de fork ;
- une valeur venue de l'extérieur (`inputs`, `github.event`) ou produite par une étape
  (`steps.<id>.outputs`) n'est jamais collée dans un script shell : elle passe par une
  variable d'environnement ;
- toute poussée sur une branche de données ignore les hooks et le moniteur de fichiers de Git,
  qu'une étape précédente aurait pu déposer dans la copie du dépôt ;
- pre-commit référence ses dépôts externes par SHA, comme les actions.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

WORKFLOWS = sorted((Path(__file__).resolve().parents[2] / ".github" / "workflows").glob("*.yml"))
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)")
PINNED = re.compile(r"^[\w.-]+/[\w.-]+(/[\w./-]+)?@[0-9a-f]{40}$")
ROOT = Path(__file__).resolve().parents[2]
OUTSIDE_VALUE = re.compile(r"\$\{\{[^}]*\b(inputs\.|github\.event\.|steps\.[\w-]+\.outputs\.)")
ENV_ASSIGNMENT = re.compile(r"^\s+[A-Z_][A-Z0-9_]*:\s*\$\{\{")


def test_workflows_are_found() -> None:
    assert len(WORKFLOWS) >= 4


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_actions_are_pinned_by_commit_sha(path: Path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        match = USES.match(line)
        if match:
            assert PINNED.match(match.group(1)), f"{path.name} : {match.group(1)}"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_no_checkout_keeps_the_token(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    checkouts = len(re.findall(r"uses:\s*actions/checkout@", text))
    assert text.count("persist-credentials: false") == checkouts


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_no_trigger_gives_write_rights_to_fork_code(path: Path) -> None:
    assert "pull_request_target" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_outside_values_reach_scripts_only_through_the_environment(path: Path) -> None:
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if OUTSIDE_VALUE.search(line):
            assert ENV_ASSIGNMENT.match(line), f"{path.name}, ligne {number} : {line.strip()}"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_pushes_ignore_hooks_left_in_the_data_copy(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "push origin" in text:
        assert "core.hooksPath=/dev/null" in text and "core.fsmonitor=false" in text
        assert not re.search(r"^\s+git (add|commit|push|diff)\b", text, re.MULTILINE)


def test_pre_commit_repositories_are_pinned_by_commit_sha() -> None:
    text = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    revs = re.findall(r"^\s+rev:\s*(\S+)", text, re.MULTILINE)
    assert revs and all(re.fullmatch(r"[0-9a-f]{40}", rev) for rev in revs)


def test_the_demo_page_is_built_without_write_rights_and_published_by_a_separate_job() -> None:
    text = (ROOT / ".github" / "workflows" / "page-demonstration.yml").read_text(encoding="utf-8")
    assert "permissions: {}" in text  # aucun droit par défaut
    build, publish = text.split("\n  publier:\n")
    assert "contents: read" in build
    assert "write" not in build.split("jobs:")[1]
    assert "pages: write" in publish and "id-token: write" in publish
    assert "contents:" not in publish and "GH_TOKEN" not in text
    assert "name: github-pages" in publish


def steps_of(path: Path) -> dict[str, str]:
    """Texte de chaque étape d'un workflow, par nom d'étape."""
    blocks = re.split(r"\n      - ", path.read_text(encoding="utf-8"))
    return {
        match.group(1): block
        for block in blocks
        if (match := re.match(r"(?:name|uses): (.+)", block))
    }


def test_the_proof_steps_give_the_token_only_to_the_steps_that_write() -> None:
    steps = steps_of(ROOT / ".github" / "workflows" / "prevision-quotidienne.yml")
    for name in (
        "Calculer l'empreinte du fichier publié",
        "Ancrer l'empreinte avec OpenTimestamps",
    ):
        assert "GH_TOKEN" not in steps[name] and "github.token" not in steps[name]
    release = steps["Publier la preuve sur GitHub"]
    # Brouillon, puis publication, puis contrôle du verrouillage et de l'empreinte (entrée 32).
    assert release.index("--draft ") < release.index("--draft=false") < release.index(".immutable")
    assert "sha256:$EMPREINTE" in release
    for name in (
        "Publier la preuve sur GitHub",
        "Enregistrer les preuves sur la branche de données",
    ):
        # Une absence fait échouer l'étape de prévision : elle doit quand même recevoir sa preuve.
        assert "always()" in steps[name]


def test_the_daily_chain_has_one_distinct_start_per_hour_and_room_to_wait() -> None:
    text = (ROOT / ".github" / "workflows" / "prevision-quotidienne.yml").read_text(
        encoding="utf-8"
    )
    crons = re.findall(r'^\s+- cron: "(.+)"$', text, re.MULTILINE)
    # Entrée 33 : 24 lignes distinctes, à la 37e minute, pour connaître l'heure prévue de chacune.
    assert sorted(crons, key=lambda c: int(c.split()[1])) == [f"37 {h} * * *" for h in range(24)]
    timeout = int(re.search(r"timeout-minutes: (\d+)", text).group(1))  # type: ignore[union-attr]
    assert 4 * 60 < timeout < 6 * 60  # 4 heures d'attente au plus, sous la limite de GitHub
    assert "inputs.depart" not in text and not re.search(r"--depart\b(?!-)", text)
