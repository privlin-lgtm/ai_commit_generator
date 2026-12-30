import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).parents[1]


def _load_workflow(name: str) -> dict[str, Any]:
    path = ROOT / ".github" / "workflows" / name
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_ci_has_required_jobs_and_quality_commands() -> None:
    workflow = _load_workflow("ci.yml")
    jobs = workflow["jobs"]

    assert set(jobs) == {"lint", "test", "build", "security_scan", "coverage_badge"}
    rendered = json.dumps(jobs)
    for command in (
        "ruff check .",
        "ruff format --check .",
        "mypy src",
        "pytest --cov-fail-under=90",
        "bandit -r src -q",
        "pip-audit",
        "python -m build",
    ):
        assert command in rendered


def test_only_the_main_branch_badge_job_can_write() -> None:
    workflow = _load_workflow("ci.yml")
    jobs = workflow["jobs"]
    badge = jobs.pop("coverage_badge")

    assert workflow["permissions"] == {"contents": "read"}
    assert all("permissions" not in job for job in jobs.values())
    assert badge["permissions"] == {"contents": "write"}
    assert "refs/heads/main" in badge["if"]
    assert "github.event_name == 'push'" in badge["if"]
    assert "pip install" not in json.dumps(badge)


def test_readme_internal_links_and_svg_are_valid() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)]+)\)", readme)
    # PyPI shows this file without the repository, so relative links break there.
    assert [t for t in targets if not t.startswith(("https://", "#"))] == []

    files = re.findall(
        r"privlin-lgtm/ai_commit_generator(?:/blob)?/main/([^)#]+)", readme
    )
    assert "docs/assets/commitgen-cli.svg" in files
    assert all((ROOT / file).is_file() for file in files)
    asset = ROOT / "docs" / "assets" / "commitgen-cli.svg"
    root = ET.parse(asset).getroot()
    assert root.tag.endswith("svg")
    assert root.find("{http://www.w3.org/2000/svg}title") is not None
    assert "<script" not in asset.read_text(encoding="utf-8").casefold()


def test_architecture_mermaid_fences_are_balanced() -> None:
    architecture = (ROOT / "docs" / "architecture.md").read_text(encoding="utf-8")
    assert architecture.count("```mermaid") == 8
    assert architecture.count("```") % 2 == 0


def test_release_workflow_uses_trusted_publishing() -> None:
    workflow = _load_workflow("release.yml")
    job = workflow["jobs"]["publish"]
    rendered = json.dumps(job)

    assert job["permissions"]["id-token"] == "write"
    assert job["environment"]["name"] == "pypi"
    assert "pypa/gh-action-pypi-publish" in rendered
    assert "password" not in rendered
