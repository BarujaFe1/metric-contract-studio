"""Mutation sanity: prove the gate fails OPEN only when protections are removed.

Each test mutates ONE deterministic check at its seam and asserts the golden
scenario's blocking signal disappears. This is the proof that our tests would
catch a regression that silently disables the protection.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from metricguard.contracts import load_contracts
from metricguard.dbt_runner import apply_scenario, build_project, copy_project

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = REPO_ROOT / "fixtures" / "dbt_demo"
SCENARIOS = REPO_ROOT / "fixtures" / "scenarios"
CONTRACTS = load_contracts(REPO_ROOT / "contracts" / "metrics.yml")

pytestmark = pytest.mark.integration


def _build_with(work_dir: Path, name: str, scenario: str | None):
    project_copy = work_dir / f"{name}-project"
    copy_project(FIXTURE, project_copy)
    if scenario is not None:
        apply_scenario(SCENARIOS / scenario, project_copy)
    return build_project(project_dir=project_copy, work_dir=work_dir, name=name)


def test_mutation_grain_check_removed_fails_open(tmp_path: Path) -> None:
    """If the grain uniqueness check stops reporting, G2 loses GRAIN_DUPLICATES."""
    import metricguard.compare as compare_module
    from metricguard.compare import compare_projects

    base = build_project(project_dir=FIXTURE, work_dir=tmp_path / "b", name="base")
    head = _build_with(tmp_path / "h", "head", "fanout_bad.sql")

    def neutered(*args: object, **kwargs: object) -> None:
        return None

    original = compare_module.grain_finding
    compare_module.grain_finding = neutered
    try:
        mutated = compare_projects(CONTRACTS, base, head, "base", "mutation-grain")
    finally:
        compare_module.grain_finding = original

    assert {f.code for f in mutated.findings} == {"METRIC_DELTA"}


def test_mutation_delta_check_removed_fails_open(tmp_path: Path) -> None:
    """If tolerance evaluation never breaches, G4 loses its blocking signal."""
    import metricguard.compare as compare_module
    from metricguard.compare import DeltaEvaluation, compare_projects

    base = build_project(project_dir=FIXTURE, work_dir=tmp_path / "b", name="base")
    head = _build_with(tmp_path / "h", "head", "big_delta.sql")

    def never_breach(spec: object, base_value: float, head_value: float) -> DeltaEvaluation:
        return DeltaEvaluation(
            absolute_delta=head_value - base_value,
            relative_delta_pct=0.0 if base_value else None,
            breached=False,
            reasons=[],
        )

    original = compare_module.evaluate_delta
    compare_module.evaluate_delta = never_breach
    try:
        mutated = compare_projects(CONTRACTS, base, head, "base", "mutation-delta")
    finally:
        compare_module.evaluate_delta = original

    assert {f.code for f in mutated.findings} == set()
    assert mutated.blocked is False
