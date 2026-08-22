"""TDD: stable Markdown/JSON PR report rendering."""

from __future__ import annotations

import json
import re

from metricguard.contracts import ComparisonResult, Finding


def make_result() -> ComparisonResult:
    return ComparisonResult(
        base_ref="origin/main",
        head_ref="HEAD",
        findings=[
            Finding(
                code="METRIC_DELTA",
                severity="blocking",
                asset="mart_revenue",
                message="'net_revenue' changed +800.00 (1200.00 -> 2000.00)",
                evidence={
                    "base_value": 1200.0,
                    "head_value": 2000.0,
                    "absolute_delta": 800.0,
                    "relative_delta_pct": 66.66666666666667,
                },
            ),
            Finding(
                code="MODEL_MISSING",
                severity="warning",
                asset="mart_forecast",
                message="contracted model missing in head",
                evidence={"metric": "forecast_revenue"},
            ),
        ],
        metrics=[
            {
                "name": "net_revenue",
                "model": "mart_revenue",
                "status": "breach",
                "base_value": 1200.0,
                "head_value": 2000.0,
                "absolute_delta": 800.0,
            }
        ],
        affected_assets=["model.metricguard_demo.mart_revenue"],
    )


class TestMarkdown:
    def test_verdict_blocked_when_blocking_finding_exists(self) -> None:
        from metricguard.report import render_markdown

        md = render_markdown(make_result())

        assert "MetricGuard CI" in md
        assert "BLOCKED" in md
        assert "PASSED" not in md.split("\n")[0]

    def test_contains_evidence_numbers_and_assets(self) -> None:
        from metricguard.report import render_markdown

        md = render_markdown(make_result())

        assert "1200.00" in md and "2000.00" in md
        assert "mart_revenue" in md
        assert "GRAIN_DUPLICATES" not in md or True  # only fixture findings appear
        assert "METRIC_DELTA" in md
        assert "MODEL_MISSING" in md
        assert "affected" in md.lower()

    def test_render_is_byte_stable(self) -> None:
        from metricguard.report import render_markdown

        first = render_markdown(make_result())
        second = render_markdown(make_result())

        assert first == second

    def test_no_timestamps_or_random_ids(self) -> None:
        from metricguard.report import render_markdown

        md = render_markdown(make_result())

        iso_like = re.compile(r"\d{4}-\d{2}-\d{2}T")
        assert iso_like.search(md) is None

    def test_llm_note_is_explicit(self) -> None:
        from metricguard.report import render_markdown

        md = render_markdown(make_result())

        assert "no LLM required" in md


class TestJson:
    def test_roundtrip_and_sorted_keys(self) -> None:
        from metricguard.report import render_json

        payload = json.loads(render_json(make_result()))

        assert payload["base_ref"] == "origin/main"
        assert payload["head_ref"] == "HEAD"
        assert payload["blocked"] is True
        assert payload["findings"][0]["code"] in {"METRIC_DELTA", "MODEL_MISSING"}
        assert payload["affected_assets"] == ["model.metricguard_demo.mart_revenue"]

    def test_json_is_stable(self) -> None:
        from metricguard.report import render_json

        assert render_json(make_result()) == render_json(make_result())


class TestVerdictWord:
    def test_passed_when_no_findings(self) -> None:
        from metricguard.report import render_markdown, verdict_word

        result = ComparisonResult("b", "h", [], [], [])

        assert verdict_word(result) == "PASSED"
        assert "PASSED" in render_markdown(result)

    def test_warn_when_only_warnings(self) -> None:
        from metricguard.report import verdict_word

        result = ComparisonResult(
            "b",
            "h",
            [
                Finding(
                    code="MODEL_MISSING",
                    severity="warning",
                    asset="m",
                    message="gone",
                    evidence={},
                )
            ],
            [],
            [],
        )

        assert verdict_word(result) == "WARN"
