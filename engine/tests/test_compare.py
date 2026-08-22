"""TDD: deterministic tolerance semantics and grain findings (pure units)."""

from __future__ import annotations

import pytest

from metricguard.contracts import MetricContractSpec


def make_spec(
    absolute: float | None = 100.0,
    relative: float | None = 2.0,
    severity: str = "blocking",
) -> MetricContractSpec:
    return MetricContractSpec(
        name="net_revenue",
        owner="analytics",
        semantic_metric="revenue",
        model="mart_revenue",
        grain=["order_id"],
        absolute_tolerance=absolute,
        relative_tolerance_pct=relative,
        severity=severity,  # type: ignore[arg-type]
    )


class TestEvaluateDelta:
    def test_identical_values_pass(self) -> None:
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), base_value=1200.0, head_value=1200.0)

        assert ev.breached is False
        assert ev.absolute_delta == 0.0
        assert ev.relative_delta_pct == 0.0

    def test_both_thresholds_exceeded_breaches(self) -> None:
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), base_value=1200.0, head_value=2000.0)

        assert ev.breached is True
        assert ev.absolute_delta == pytest_approx(800.0)
        assert ev.relative_delta_pct == pytest_approx(66.66666666666667)

    def test_absolute_exceeded_but_relative_within_passes(self) -> None:
        # Documented semantics: when both thresholds are configured, ALL must be
        # exceeded to block. abs 120 > 100 but pct 1.2% < 2% -> PASS (conservative).
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), base_value=10000.0, head_value=10120.0)

        assert ev.breached is False

    def test_relative_exceeded_but_absolute_within_passes(self) -> None:
        # abs 30 <= 100 but pct 2.5% > 2% -> PASS under all-thresholds rule.
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), base_value=1200.0, head_value=1230.0)

        assert ev.breached is False

    def test_only_relative_configured_governs_alone(self) -> None:
        from metricguard.compare import evaluate_delta

        spec = make_spec(absolute=None, relative=2.0)

        breached = evaluate_delta(spec, 1200.0, 1230.0)
        passed = evaluate_delta(spec, 1200.0, 1205.0)

        assert breached.breached is True
        assert passed.breached is False

    def test_only_absolute_configured_governs_alone(self) -> None:
        from metricguard.compare import evaluate_delta

        spec = make_spec(absolute=100.0, relative=None)

        breached = evaluate_delta(spec, 10000.0, 10120.0)
        passed = evaluate_delta(spec, 1200.0, 1230.0)

        assert breached.breached is True
        assert passed.breached is False

    def test_no_thresholds_configured_never_breaches(self) -> None:
        from metricguard.compare import evaluate_delta

        spec = make_spec(absolute=None, relative=None)

        ev = evaluate_delta(spec, 1200.0, 99999.0)

        assert ev.breached is False

    def test_zero_base_with_nonzero_head_is_infinite_growth_for_relative_rule(
        self,
    ) -> None:
        from metricguard.compare import evaluate_delta

        spec = make_spec(absolute=None, relative=2.0)

        ev = evaluate_delta(spec, 0.0, 1.0)

        assert ev.relative_delta_pct is None
        assert ev.breached is True

    def test_negative_delta_uses_magnitudes(self) -> None:
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), base_value=1200.0, head_value=600.0)

        assert ev.breached is True
        assert ev.absolute_delta == pytest_approx(-600.0)
        assert ev.relative_delta_pct == pytest_approx(-50.0)

    def test_reasons_name_each_exceeded_threshold(self) -> None:
        from metricguard.compare import evaluate_delta

        ev = evaluate_delta(make_spec(), 1200.0, 2000.0)

        joined = "; ".join(ev.reasons)
        assert "800.00" in joined and "100.00" in joined
        assert "66.7" in joined and "2.0%" in joined


class TestGrainFinding:
    def test_duplicates_produce_blocking_finding_with_evidence(self) -> None:
        from metricguard.compare import grain_finding

        finding = grain_finding(
            spec=make_spec(),
            asset="mart_revenue",
            total_rows=18,
            distinct_grain_rows=12,
            duplicate_sample=[{"order_id": 1001, "rows": 2}, {"order_id": 1005, "rows": 3}],
        )

        assert finding is not None
        assert finding.code == "GRAIN_DUPLICATES"
        assert finding.severity == "blocking"
        assert finding.asset == "mart_revenue"
        assert finding.evidence["total_rows"] == 18
        assert finding.evidence["distinct_grain_rows"] == 12
        assert finding.evidence["duplicated_rows"] == 6
        assert len(finding.evidence["duplicate_sample"]) == 2  # type: ignore[index]

    def test_unique_grain_produces_no_finding(self) -> None:
        from metricguard.compare import grain_finding

        finding = grain_finding(
            spec=make_spec(),
            asset="mart_revenue",
            total_rows=12,
            distinct_grain_rows=12,
            duplicate_sample=[],
        )

        assert finding is None


class TestSeverityRouting:
    def test_warning_spec_yields_warning_findings(self) -> None:
        from metricguard.compare import evaluate_delta, grain_finding

        spec = make_spec(severity="warning")

        assert evaluate_delta(spec, 1200.0, 2000.0).breached is True
        finding = grain_finding(spec, "mart_revenue", 18, 12, [])
        assert finding is not None and finding.severity == "warning"


def pytest_approx(value: float) -> object:
    return pytest.approx(value)
