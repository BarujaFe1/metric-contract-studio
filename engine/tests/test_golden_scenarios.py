"""Golden scenarios G1-G6: product contracts executed against real dbt/DuckDB.

Each scenario is a deterministic acceptance test:
  G1 healthy baseline passes
  G2 fanout JOIN blocks (grain + metric delta)
  G3 small change within tolerance passes
  G4 large semantic delta without grain violation blocks
  G5 removed model warns downstream
  G6 gate output is byte-identical with LLM explainer on/off
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from metricguard.contracts import load_contracts
from metricguard.dbt_runner import (
    apply_scenario,
    build_project,
    copy_project,
    remove_model,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = REPO_ROOT / "fixtures" / "dbt_demo"
SCENARIOS = REPO_ROOT / "fixtures" / "scenarios"
CONTRACTS = load_contracts(REPO_ROOT / "contracts" / "metrics.yml")

pytestmark = pytest.mark.integration


def build_side(work_dir: Path, name: str, scenario: str | None = None) -> object:
    project_copy = work_dir / f"{name}-project"
    copy_project(FIXTURE, project_copy)
    if scenario is not None:
        apply_scenario(SCENARIOS / scenario, project_copy)
    return build_project(project_dir=project_copy, work_dir=work_dir, name=name)


@pytest.fixture(scope="module")
def healthy_base(tmp_path_factory: pytest.TempPathFactory) -> object:
    return build_project(
        project_dir=FIXTURE,
        work_dir=tmp_path_factory.mktemp("g-base"),
        name="base",
    )


def codes(result: object) -> set[str]:
    return {f.code for f in result.findings}  # type: ignore[attr-defined]


class TestG1HealthyBaseline:
    def test_healthy_vs_healthy_passes(self, healthy_base: object, tmp_path: Path) -> None:
        from metricguard.compare import compare_projects

        head = build_side(tmp_path, "head")
        result = compare_projects(CONTRACTS, healthy_base, head, "base", "G1")  # type: ignore[arg-type]

        assert result.blocked is False
        assert result.findings == []
        assert result.metrics[0]["status"] == "ok"
        assert result.metrics[0]["base_value"] == 1200.0


class TestG2Fanout:
    def test_fanout_join_blocks_with_grain_and_delta(
        self, healthy_base: object, tmp_path: Path
    ) -> None:
        from metricguard.compare import compare_projects

        head = build_side(tmp_path, "head", scenario="fanout_bad.sql")
        result = compare_projects(CONTRACTS, healthy_base, head, "base", "G2")  # type: ignore[arg-type]

        assert result.blocked is True
        assert {"GRAIN_DUPLICATES", "METRIC_DELTA"} <= codes(result)
        metric = result.metrics[0]
        assert metric["base_value"] == 1200.0
        assert metric["head_value"] == 2000.0
        grain = next(f for f in result.findings if f.code == "GRAIN_DUPLICATES")
        assert grain.evidence["duplicated_rows"] == 6
        assert grain.evidence["likely_cause"] == "fanout join (N:1 -> N:N)"

    def test_report_is_blocked_and_deterministic(
        self, healthy_base: object, tmp_path: Path
    ) -> None:
        from metricguard.compare import compare_projects
        from metricguard.report import render_markdown

        head_a = build_side(tmp_path, "heada", scenario="fanout_bad.sql")
        head_b = build_side(tmp_path, "headb", scenario="fanout_bad.sql")

        md_a = render_markdown(
            compare_projects(CONTRACTS, healthy_base, head_a, "base", "G2")  # type: ignore[arg-type]
        )
        md_b = render_markdown(
            compare_projects(CONTRACTS, healthy_base, head_b, "base", "G2")  # type: ignore[arg-type]
        )

        assert md_a == md_b
        assert "BLOCKED" in md_a.splitlines()[0]


class TestG3SmallChange:
    def test_change_within_tolerance_passes(
        self, healthy_base: object, tmp_path: Path
    ) -> None:
        from metricguard.compare import compare_projects

        head = build_side(tmp_path, "head", scenario="small_change.sql")
        result = compare_projects(CONTRACTS, healthy_base, head, "base", "G3")  # type: ignore[arg-type]

        assert result.blocked is False
        assert codes(result) == set()
        metric = result.metrics[0]
        assert metric["status"] == "ok"
        assert metric["head_value"] == 1205.0


class TestG4SemanticDelta:
    def test_large_delta_without_grain_violation_blocks_on_delta_only(
        self, healthy_base: object, tmp_path: Path
    ) -> None:
        from metricguard.compare import compare_projects

        head = build_side(tmp_path, "head", scenario="big_delta.sql")
        result = compare_projects(CONTRACTS, healthy_base, head, "base", "G4")  # type: ignore[arg-type]

        assert result.blocked is True
        assert codes(result) == {"METRIC_DELTA"}
        delta = next(f for f in result.findings if f.code == "METRIC_DELTA")
        assert delta.evidence["grain_clean"] is True
        assert delta.evidence["head_value"] == 2400.0


class TestG5RemovedModel:
    def test_removed_contracted_model_warns_and_lists_downstream(
        self, tmp_path: Path
    ) -> None:
        from metricguard.compare import compare_projects

        base = build_project(project_dir=FIXTURE, work_dir=tmp_path / "b", name="base")
        head_project = copy_project(FIXTURE, tmp_path / "head-project")
        remove_model("mart_revenue", head_project)
        head = build_project(project_dir=head_project, work_dir=tmp_path / "h", name="head")

        result = compare_projects(CONTRACTS, base, head, "base", "G5")

        assert result.blocked is False  # warning severity does not gate
        assert codes(result) == {"MODEL_MISSING"}
        missing = result.findings[0]
        assert missing.severity == "warning"
        assert "mart_revenue" in missing.message


class TestG6LlmOff:
    def test_gate_identical_without_any_llm_dependency(
        self, healthy_base: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from metricguard.compare import compare_projects
        from metricguard.report import render_json, render_markdown

        head = build_side(tmp_path, "head", scenario="fanout_bad.sql")

        monkeypatch.delenv("METRICGUARD_LLM_EXPLAIN", raising=False)
        off_md = render_markdown(
            compare_projects(CONTRACTS, healthy_base, head, "base", "G6-off")  # type: ignore[arg-type]
        )
        off_json = render_json(
            compare_projects(CONTRACTS, healthy_base, head, "base", "G6-off")  # type: ignore[arg-type]
        )

        monkeypatch.setenv("METRICGUARD_LLM_EXPLAIN", "on")
        on_md = render_markdown(
            compare_projects(CONTRACTS, healthy_base, head, "base", "G6-on")  # type: ignore[arg-type]
        )
        on_json = render_json(
            compare_projects(CONTRACTS, healthy_base, head, "base", "G6-on")  # type: ignore[arg-type]
        )

        # refs differ only in label; strip labels to compare gate substance
        assert off_md.replace("G6-off", "X") == on_md.replace("G6-on", "X")
        assert json.loads(off_json.replace("G6-off", "X")) == json.loads(
            on_json.replace("G6-on", "X")
        )
        assert "no LLM required" in off_md
