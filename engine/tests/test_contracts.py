"""TDD: contract file loading and canonical dataclasses."""

from pathlib import Path

import pytest


def test_load_contracts_parses_canonical_yaml(tmp_path: Path) -> None:
    from metricguard.contracts import load_contracts

    yaml_file = tmp_path / "metrics.yml"
    yaml_file.write_text(
        """
version: 1
metrics:
  - name: net_revenue
    owner: analytics
    semantic_metric: revenue
    model: mart_revenue
    grain: [order_id]
    absolute_tolerance: 100.0
    relative_tolerance_pct: 2.0
    severity: blocking
""",
        encoding="utf-8",
    )

    contracts = load_contracts(yaml_file)

    assert contracts.version == 1
    assert len(contracts.metrics) == 1
    spec = contracts.metrics[0]
    assert spec.name == "net_revenue"
    assert spec.owner == "analytics"
    assert spec.semantic_metric == "revenue"
    assert spec.model == "mart_revenue"
    assert spec.grain == ["order_id"]
    assert spec.absolute_tolerance == 100.0
    assert spec.relative_tolerance_pct == 2.0
    assert spec.severity == "blocking"


def test_load_contracts_rejects_missing_grain_with_actionable_error(
    tmp_path: Path,
) -> None:
    from metricguard.contracts import ContractLoadError, load_contracts

    yaml_file = tmp_path / "metrics.yml"
    yaml_file.write_text(
        """
version: 1
metrics:
  - name: net_revenue
    owner: analytics
    semantic_metric: revenue
    model: mart_revenue
    severity: blocking
""",
        encoding="utf-8",
    )

    with pytest.raises(ContractLoadError) as excinfo:
        load_contracts(yaml_file)

    message = str(excinfo.value)
    assert "net_revenue" in message
    assert "grain" in message.lower()


def test_finding_and_comparison_result_are_frozen_dataclasses() -> None:
    import dataclasses

    from metricguard.contracts import ComparisonResult, Finding

    finding = Finding(
        code="GRAIN_DUPLICATES",
        severity="blocking",
        asset="mart_revenue",
        message="duplicate grain",
        evidence={"duplicates": 2},
    )
    result = ComparisonResult(
        base_ref="base",
        head_ref="head",
        findings=[finding],
        metrics=[],
        affected_assets=[],
    )

    for cls in (Finding, ComparisonResult):
        assert dataclasses.is_dataclass(cls)
        assert cls.__dataclass_params__.frozen is True  # type: ignore[attr-defined]

    try:
        finding.code = "MUTATED"  # type: ignore[misc]
        raise AssertionError("Finding must be frozen")
    except dataclasses.FrozenInstanceError:
        pass


def test_severity_must_be_known_literal(tmp_path: Path) -> None:
    from metricguard.contracts import ContractLoadError, load_contracts

    yaml_file = tmp_path / "metrics.yml"
    yaml_file.write_text(
        """
version: 1
metrics:
  - name: net_revenue
    owner: analytics
    semantic_metric: revenue
    model: mart_revenue
    grain: [order_id]
    severity: fatal
""",
        encoding="utf-8",
    )

    with pytest.raises(ContractLoadError):
        load_contracts(yaml_file)


def test_duplicate_metric_names_rejected(tmp_path: Path) -> None:
    from metricguard.contracts import ContractLoadError, load_contracts

    yaml_file = tmp_path / "metrics.yml"
    yaml_file.write_text(
        """
version: 1
metrics:
  - name: net_revenue
    owner: a
    semantic_metric: revenue
    model: m
    grain: [order_id]
    severity: blocking
  - name: net_revenue
    owner: b
    semantic_metric: revenue
    model: m
    grain: [order_id]
    severity: warning
""",
        encoding="utf-8",
    )

    with pytest.raises(ContractLoadError):
        load_contracts(yaml_file)
