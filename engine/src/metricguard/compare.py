"""Deterministic base vs head comparison: grain uniqueness, fanout and metric deltas.

Tolerance policy (documented in docs/METRICGUARD_METHOD.md): when several
thresholds are configured on one metric, ALL of them must be exceeded to gate.
This conservative rule keeps noisy drift out of the blocking set.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import duckdb

from .contracts import (
    ComparisonResult,
    ContractsFile,
    Finding,
    MetricContractSpec,
)
from .dbt_runner import DbtBuildResult
from .lineage import affected_assets as lineage_affected_assets

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_DELTA_RULE_TEXT = "gate breaches only when every configured tolerance is exceeded"


class CompareError(Exception):
    """Raised when a comparison cannot be executed deterministically."""


@dataclass(frozen=True)
class DeltaEvaluation:
    absolute_delta: float
    relative_delta_pct: float | None
    breached: bool
    reasons: list[str]


def _validate_identifier(name: str) -> str:
    if not _IDENTIFIER.match(name):
        raise CompareError(f"Unsafe identifier from contract: {name!r}")
    return name


def evaluate_delta(
    spec: MetricContractSpec, base_value: float, head_value: float
) -> DeltaEvaluation:
    """Evaluate tolerances deterministically.

    ``relative_delta_pct`` is ``None`` for undefined ratios (zero base with
    non-zero head), which counts as exceeded for the relative rule.
    """
    absolute_delta = head_value - base_value
    if base_value != 0:
        relative = absolute_delta / abs(base_value) * 100.0
    else:
        relative = 0.0 if head_value == 0 else None

    conditions: list[bool] = []
    reasons: list[str] = []

    if spec.absolute_tolerance is not None:
        exceeded = abs(absolute_delta) > spec.absolute_tolerance
        conditions.append(exceeded)
        if exceeded:
            reasons.append(
                f"absolute delta {absolute_delta:+.2f} exceeds ±{spec.absolute_tolerance:.2f}"
            )
    if spec.relative_tolerance_pct is not None:
        if relative is None:
            exceeded = True
            reasons.append(
                f"relative delta undefined (base 0.00 -> head {head_value:.2f}) "
                f"exceeds ±{spec.relative_tolerance_pct:.1f}%"
            )
        else:
            exceeded = abs(relative) > spec.relative_tolerance_pct
            if exceeded:
                reasons.append(
                    f"relative delta {relative:+.1f}% exceeds "
                    f"±{spec.relative_tolerance_pct:.1f}%"
                )
        conditions.append(exceeded)

    breached = all(conditions) if conditions else False
    return DeltaEvaluation(
        absolute_delta=absolute_delta,
        relative_delta_pct=relative,
        breached=breached,
        reasons=reasons,
    )


def grain_finding(
    spec: MetricContractSpec,
    asset: str,
    total_rows: int,
    distinct_grain_rows: int,
    duplicate_sample: list[dict[str, Any]],
) -> Finding | None:
    duplicated = total_rows - distinct_grain_rows
    if duplicated <= 0:
        return None
    return Finding(
        code="GRAIN_DUPLICATES",
        severity=spec.severity,
        asset=asset,
        message=(
            f"grain {spec.grain} is not unique in '{asset}': {total_rows} rows "
            f"but {distinct_grain_rows} distinct keys ({duplicated} duplicated)"
        ),
        evidence={
            "grain": list(spec.grain),
            "total_rows": total_rows,
            "distinct_grain_rows": distinct_grain_rows,
            "duplicated_rows": duplicated,
            "duplicate_sample": duplicate_sample,
            "likely_cause": "fanout join (N:1 -> N:N)",
        },
    )


def _find_model_node(manifest: dict[str, Any], model_name: str) -> dict[str, Any] | None:
    for node in manifest.get("nodes", {}).values():
        if isinstance(node, dict) and node.get("resource_type") == "model":
            if node.get("name") == model_name:
                return node
    return None


def _columns_of(con: duckdb.DuckDBPyConnection, relation_name: str) -> list[str]:
    rows = con.execute(f'describe {relation_name}').fetchall()
    return [str(row[0]).lower() for row in rows]


def _relation_for(node: dict[str, Any], model_name: str) -> str:
    relation = node.get("relation_name")
    if not relation:
        raise CompareError(
            f"Model '{model_name}' has no relation_name in manifest; was it built?"
        )
    return str(relation)


def _stats(
    con: duckdb.DuckDBPyConnection,
    relation_name: str,
    grain: list[str],
    value_column: str,
) -> tuple[float, int, int, list[dict[str, Any]]]:
    value_expr = f'sum("{value_column}")'
    grain_select = ", ".join(f'"{col}"' for col in grain)
    row = con.execute(
        f"select {value_expr}, count(*) from {relation_name}"
    ).fetchone()
    assert row is not None
    total = int(row[1])

    distinct_row = con.execute(
        f"select count(*) from (select distinct {grain_select} from {relation_name})"
    ).fetchone()
    assert distinct_row is not None
    distinct = int(distinct_row[0])

    sample_rows = con.execute(
        f"select {grain_select}, count(*) as __rows from {relation_name} "
        f"group by {grain_select} having count(*) > 1 order by __rows desc limit 5"
    ).fetchall()
    names = [*grain, "__rows"]
    sample = [dict(zip(names, (float(v) if isinstance(v, float) else v for v in r))) for r in sample_rows]

    value = float(row[0]) if row[0] is not None else 0.0
    return value, total, distinct, sample


def _shape_mismatch(
    spec: MetricContractSpec, asset: str, missing: list[str], available: list[str]
) -> Finding:
    return Finding(
        code="SHAPE_MISMATCH",
        severity="blocking",
        asset=asset,
        message=(
            f"contracted columns {missing} are missing from '{asset}' output"
        ),
        evidence={
            "expected_columns": [spec.semantic_metric, *spec.grain],
            "missing_columns": missing,
            "available_columns": available,
        },
    )


def compare_projects(
    contracts: ContractsFile,
    base_build: DbtBuildResult,
    head_build: DbtBuildResult,
    base_ref: str,
    head_ref: str,
) -> ComparisonResult:
    """Compare two built dbt projects against the contract file."""
    findings: list[Finding] = []
    records: list[dict[str, object]] = []

    for spec in contracts.metrics:
        model_name = _validate_identifier(spec.model)
        value_column = _validate_identifier(spec.semantic_metric)
        grain_cols = [_validate_identifier(col) for col in spec.grain]

        node_base = _find_model_node(base_build.manifest, model_name)
        node_head = _find_model_node(head_build.manifest, model_name)

        if node_head is None and node_base is None:
            findings.append(
                Finding(
                    code="MODEL_ABSENT_IN_BOTH",
                    severity="info",
                    asset=model_name,
                    message=f"contracted model '{model_name}' absent in both refs",
                    evidence={"metric": spec.name},
                )
            )
            records.append(_record(spec, status="missing_in_both"))
            continue

        if node_head is None:
            findings.append(
                Finding(
                    code="MODEL_MISSING",
                    severity="warning",
                    asset=model_name,
                    message=(
                        f"contracted model '{model_name}' is missing in head ref "
                        f"'{head_ref}'; downstream consumers lose '{spec.name}'"
                    ),
                    evidence={"metric": spec.name, "base_ref_present": node_base is not None},
                )
            )
            records.append(_record(spec, status="missing_model"))
            continue

        head_relation = _relation_for(node_head, model_name)
        with duckdb.connect(str(head_build.duckdb_path), read_only=True) as head_con:
            available_head = _columns_of(head_con, head_relation)
            expected = [value_column, *grain_cols]
            missing = [c for c in expected if c not in available_head]
            if missing:
                findings.append(
                    _shape_mismatch(spec, model_name, missing, available_head)
                )
                records.append(_record(spec, status="shape_mismatch"))
                continue

            head_value, total_rows, distinct_rows, sample = _stats(
                head_con, head_relation, grain_cols, value_column
            )

        grain_result = grain_finding(
            spec=spec,
            asset=model_name,
            total_rows=total_rows,
            distinct_grain_rows=distinct_rows,
            duplicate_sample=sample,
        )
        if grain_result is not None:
            findings.append(grain_result)

        if node_base is None:
            findings.append(
                Finding(
                    code="NEW_IN_HEAD",
                    severity="info",
                    asset=model_name,
                    message=(
                        f"model '{model_name}' exists only in head; no baseline to compare"
                    ),
                    evidence={"metric": spec.name},
                )
            )
            records.append(
                _record(spec, status="new_in_head", head_value=head_value)
            )
            continue

        base_relation = _relation_for(node_base, model_name)
        with duckdb.connect(str(base_build.duckdb_path), read_only=True) as base_con:
            available_base = _columns_of(base_con, base_relation)
            expected = [value_column, *grain_cols]
            missing_base = [c for c in expected if c not in available_base]
            if missing_base:
                findings.append(
                    _shape_mismatch(spec, model_name, missing_base, available_base)
                )
                records.append(_record(spec, status="shape_mismatch"))
                continue
            base_value, _, _, _ = _stats(
                base_con, base_relation, grain_cols, value_column
            )

        evaluation = evaluate_delta(spec, base_value, head_value)
        status = "breach" if evaluation.breached else "ok"
        record = _record(
            spec,
            status=status,
            base_value=base_value,
            head_value=head_value,
            evaluation=evaluation,
        )
        records.append(record)

        if evaluation.breached:
            findings.append(
                Finding(
                    code="METRIC_DELTA",
                    severity=spec.severity,
                    asset=model_name,
                    message=(
                        f"'{spec.name}' changed {evaluation.absolute_delta:+.2f} "
                        f"({base_value:.2f} -> {head_value:.2f}); "
                        + "; ".join(evaluation.reasons)
                        + f" [{_DELTA_RULE_TEXT}]"
                    ),
                    evidence={
                        "base_value": base_value,
                        "head_value": head_value,
                        "absolute_delta": evaluation.absolute_delta,
                        "relative_delta_pct": evaluation.relative_delta_pct,
                        "absolute_tolerance": spec.absolute_tolerance,
                        "relative_tolerance_pct": spec.relative_tolerance_pct,
                        "rule": _DELTA_RULE_TEXT,
                        "grain_clean": grain_result is None,
                        "reasons": list(evaluation.reasons),
                    },
                )
            )

    affected = lineage_affected_assets(base_build.manifest, head_build.manifest)

    result = ComparisonResult(
        base_ref=base_ref,
        head_ref=head_ref,
        findings=findings,
        metrics=records,
        affected_assets=affected,
    )
    # canonical ordering for stable reports
    object.__setattr__(
        result, "findings", result.sorted_findings()
    )
    return result


def _record(
    spec: MetricContractSpec,
    status: str,
    base_value: float | None = None,
    head_value: float | None = None,
    evaluation: DeltaEvaluation | None = None,
) -> dict[str, object]:
    record: dict[str, object] = {
        "name": spec.name,
        "owner": spec.owner,
        "model": spec.model,
        "semantic_metric": spec.semantic_metric,
        "grain": list(spec.grain),
        "severity": spec.severity,
        "status": status,
        "base_value": base_value,
        "head_value": head_value,
        "absolute_tolerance": spec.absolute_tolerance,
        "relative_tolerance_pct": spec.relative_tolerance_pct,
    }
    if evaluation is not None:
        record["absolute_delta"] = evaluation.absolute_delta
        record["relative_delta_pct"] = evaluation.relative_delta_pct
    return record
