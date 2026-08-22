"""Canonical contracts: YAML spec loading and result dataclasses.

The Finding/ComparisonResult shapes are the project's canonical interface:
deterministic, serializable, and free of any LLM dependency.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

Severity = Literal["info", "warning", "blocking"]

SEVERITY_ORDER: dict[Severity, int] = {"blocking": 0, "warning": 1, "info": 2}


class MetricContractSpec(BaseModel):
    """One contracted metric: identity, grain and tolerance policy."""

    model_config = ConfigDict(extra="forbid")

    name: str
    owner: str
    semantic_metric: str
    model: str
    grain: list[str] = Field(min_length=1)
    absolute_tolerance: float | None = None
    relative_tolerance_pct: float | None = None
    severity: Severity


class ContractsFile(BaseModel):
    """Root schema of ``contracts/metrics.yml``."""

    model_config = ConfigDict(extra="forbid")

    version: int
    metrics: list[MetricContractSpec]


class ContractLoadError(Exception):
    """Raised when the contract file cannot be loaded; message is actionable."""


@dataclass(frozen=True)
class Finding:
    code: str
    severity: Literal["info", "warning", "blocking"]
    asset: str
    message: str
    evidence: dict[str, object]


@dataclass(frozen=True)
class ComparisonResult:
    base_ref: str
    head_ref: str
    findings: list[Finding]
    metrics: list[dict[str, object]]
    affected_assets: list[str]

    @property
    def blocked(self) -> bool:
        return any(f.severity == "blocking" for f in self.findings)

    def sorted_findings(self) -> list[Finding]:
        return sorted(
            self.findings,
            key=lambda f: (SEVERITY_ORDER[f.severity], f.asset, f.code, f.message),
        )


def _validate_contracts(raw: Any, source: Path) -> ContractsFile:
    try:
        parsed = ContractsFile.model_validate(raw)
    except ValidationError as exc:
        details: list[str] = []
        metrics_raw = raw.get("metrics") if isinstance(raw, dict) else None
        for error in exc.errors():
            parts = [str(part) for part in error["loc"]]
            metric_hint = ""
            if (
                len(parts) >= 2
                and parts[0] == "metrics"
                and parts[1].isdigit()
                and isinstance(metrics_raw, list)
            ):
                index = int(parts[1])
                if 0 <= index < len(metrics_raw):
                    candidate = metrics_raw[index]
                    if isinstance(candidate, dict):
                        metric_hint = f" (metric '{candidate.get('name', '?')}')"
            details.append(
                f"- {'.'.join(parts)}{metric_hint}: {error['msg']}"
            )
        raise ContractLoadError(
            f"Invalid contract file {source}:\n" + "\n".join(details)
        ) from exc

    names = [spec.name for spec in parsed.metrics]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ContractLoadError(
            f"Invalid contract file {source}: duplicate metric names: "
            + ", ".join(duplicates)
        )
    return parsed


def load_contracts(path: Path) -> ContractsFile:
    """Load and validate a metrics contract YAML file."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ContractLoadError(f"Contract file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ContractLoadError(f"Invalid YAML in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ContractLoadError(
            f"Invalid contract file {path}: top-level document must be a mapping"
        )
    return _validate_contracts(raw, path)
