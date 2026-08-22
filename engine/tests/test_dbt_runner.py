"""TDD: isolated dbt builds over the synthetic DuckDB demo project."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = REPO_ROOT / "fixtures" / "dbt_demo"
SCENARIOS = REPO_ROOT / "fixtures" / "scenarios"

pytestmark = pytest.mark.integration


def mart_stats(duckdb_path: Path) -> tuple[float, int, int]:
    con = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        row = con.execute(
            'select sum(revenue), count(*), count(distinct order_id) '
            'from main.mart_revenue'
        ).fetchone()
        assert row is not None
        return float(row[0]), int(row[1]), int(row[2])
    finally:
        con.close()


def test_builds_healthy_fixture_one_row_per_order(tmp_path: Path) -> None:
    from metricguard.dbt_runner import build_project

    result = build_project(project_dir=FIXTURE, work_dir=tmp_path, name="base")

    assert result.duckdb_path.exists()
    assert "model.metricguard_demo.mart_revenue" in result.manifest["nodes"]
    revenue, rows, distinct_orders = mart_stats(result.duckdb_path)
    assert revenue == 1200.0
    assert rows == 12
    assert distinct_orders == 12


def test_builds_are_isolated_per_name(tmp_path: Path) -> None:
    from metricguard.dbt_runner import build_project

    base = build_project(project_dir=FIXTURE, work_dir=tmp_path, name="base")
    head = build_project(project_dir=FIXTURE, work_dir=tmp_path, name="head")

    assert base.duckdb_path != head.duckdb_path
    assert base.manifest_path != head.manifest_path


def test_apply_scenario_swaps_model_sql_by_directive(tmp_path: Path) -> None:
    from metricguard.dbt_runner import apply_scenario, build_project, copy_project

    project_copy = tmp_path / "head-project"
    copy_project(FIXTURE, project_copy)

    model_name = apply_scenario(SCENARIOS / "fanout_bad.sql", project_dir=project_copy)
    assert model_name == "mart_revenue"

    result = build_project(project_dir=project_copy, work_dir=tmp_path, name="head")

    revenue, rows, distinct_orders = mart_stats(result.duckdb_path)
    assert revenue == 2000.0
    assert rows == 18
    assert distinct_orders == 12


def test_build_failure_raises_with_output_tail(tmp_path: Path) -> None:
    from metricguard.dbt_runner import DbtRunnerError, build_project, copy_project

    broken = tmp_path / "broken-project"
    copy_project(FIXTURE, broken)
    (broken / "models" / "mart_revenue.sql").write_text(
        "select * from {{ ref('does_not_exist') }}", encoding="utf-8"
    )

    with pytest.raises(DbtRunnerError) as excinfo:
        build_project(project_dir=broken, work_dir=tmp_path, name="broken")

    assert "does_not_exist" in str(excinfo.value)


def test_materialize_ref_falls_back_when_ref_lacks_scaffold(tmp_path: Path) -> None:
    from metricguard.dbt_runner import materialize_ref

    # e6d0920 is the recovered main BEFORE fixtures existed.
    dest = materialize_ref(REPO_ROOT, "e6d0920", tmp_path / "base")

    assert (dest / "fixtures" / "dbt_demo" / "dbt_project.yml").exists()
    assert (dest / "contracts" / "metrics.yml").exists()
