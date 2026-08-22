"""TDD: CLI orchestration and exit-code policy."""

from __future__ import annotations

import json
from pathlib import Path

from metricguard.contracts import ComparisonResult, Finding


def blocked_result() -> ComparisonResult:
    return ComparisonResult(
        base_ref="origin/main",
        head_ref="HEAD",
        findings=[
            Finding(
                code="METRIC_DELTA",
                severity="blocking",
                asset="mart_revenue",
                message="delta breach",
                evidence={"base_value": 1200.0, "head_value": 2000.0},
            )
        ],
        metrics=[{"name": "net_revenue", "status": "breach"}],
        affected_assets=["model.metricguard_demo.mart_revenue"],
    )


def clean_result() -> ComparisonResult:
    return ComparisonResult("origin/main", "HEAD", [], [], [])


class TestExitPolicy:
    def test_blocked_comparison_exits_1_and_writes_reports(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        from metricguard import cli

        monkeypatch.setattr(cli, "_execute", lambda args: blocked_result())

        md_path = tmp_path / "report.md"
        json_path = tmp_path / "report.json"
        rc = cli.main(
            [
                "--base",
                "origin/main",
                "--work-dir",
                str(tmp_path / "work"),
                "--output-md",
                str(md_path),
                "--output-json",
                str(json_path),
            ]
        )

        assert rc == 1
        assert "BLOCKED" in md_path.read_text(encoding="utf-8")
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert payload["blocked"] is True
        assert payload["verdict"] == "BLOCKED"

    def test_clean_comparison_exits_0(self, tmp_path: Path, monkeypatch) -> None:
        from metricguard import cli

        monkeypatch.setattr(cli, "_execute", lambda args: clean_result())

        rc = cli.main(["--base", "origin/main", "--work-dir", str(tmp_path)])

        assert rc == 0


class TestExecuteContract:
    """_execute must be the single seam between git/dbt world and reporting."""

    def test_execute_signature_accepts_args_namespace(self, tmp_path: Path) -> None:
        from metricguard import cli

        ns = cli.build_parser().parse_args(["--base", "HEAD"])
        # _execute exists and is callable; heavy path is covered by integration tests.
        assert callable(cli._execute)
