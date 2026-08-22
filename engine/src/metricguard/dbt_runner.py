"""Isolated dbt builds: one DuckDB database and target dir per comparison side."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class DbtRunnerError(Exception):
    """Raised when a dbt invocation fails; message carries the output tail."""


@dataclass(frozen=True)
class DbtBuildResult:
    project_dir: Path
    manifest_path: Path
    manifest: dict[str, Any]
    duckdb_path: Path


def _find_dbt() -> str:
    override = os.environ.get("METRICGUARD_DBT_BIN")
    if override:
        return override
    found = shutil.which("dbt")
    if found:
        return found
    raise DbtRunnerError(
        "dbt executable not found on PATH. Install engine dependencies "
        "(uv sync) so the venv provides dbt, or set METRICGUARD_DBT_BIN."
    )


def _output_tail(text: str, lines: int = 40) -> str:
    stripped = [line for line in (text or "").splitlines()]
    return "\n".join(stripped[-lines:])


def _run_dbt(
    command: list[str], project_dir: Path, target_path: Path, profiles_dir: Path, log_path: Path
) -> None:
    env = os.environ.copy()
    env.setdefault("DO_NOT_TRACK", "1")
    env.setdefault("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")
    proc = subprocess.run(
        [
            *_find_dbt_parts(),
            *command,
            "--project-dir",
            str(project_dir),
            "--target-path",
            str(target_path),
            "--profiles-dir",
            str(profiles_dir),
            "--log-path",
            str(log_path),
            "--no-use-colors",
            "--quiet",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    if proc.returncode != 0:
        combined = f"{proc.stdout}\n{proc.stderr}".strip()
        raise DbtRunnerError(
            f"dbt {command[0]} failed (exit {proc.returncode}):\n{_output_tail(combined)}"
        )


def _find_dbt_parts() -> list[str]:
    executable = _find_dbt()
    return [executable]


def _write_profiles(profiles_dir: Path, duckdb_path: Path) -> None:
    profiles_dir.mkdir(parents=True, exist_ok=True)
    content = (
        "metricguard_demo:\n"
        "  target: dev\n"
        "  outputs:\n"
        "    dev:\n"
        "      type: duckdb\n"
        f"      path: {duckdb_path.as_posix()}\n"
        "      threads: 1\n"
    )
    (profiles_dir / "profiles.yml").write_text(content, encoding="utf-8")


def copy_project(source: Path, destination: Path) -> Path:
    """Copy a dbt project directory (fixtures are templates, never built in place)."""
    return Path(shutil.copytree(source, destination))


def apply_scenario(scenario_sql: Path, project_dir: Path) -> str:
    """Overwrite the model referenced by a scenario file's ``-- model:`` directive."""
    text = scenario_sql.read_text(encoding="utf-8")
    header = next((line for line in text.splitlines() if line.strip()), "")
    directive = header.strip().lstrip("-").strip()
    if not directive.startswith("model:"):
        raise DbtRunnerError(
            f"Scenario {scenario_sql} must start with a '-- model: <name>' directive"
        )
    model_name = directive.split(":", 1)[1].strip()
    if not model_name.replace("_", "").isalnum():
        raise DbtRunnerError(f"Unsafe model name in scenario {scenario_sql}: {model_name!r}")
    model_file = project_dir / "models" / f"{model_name}.sql"
    model_file.parent.mkdir(parents=True, exist_ok=True)
    model_file.write_text(text, encoding="utf-8")
    return model_name


def remove_model(model_name: str, project_dir: Path) -> None:
    """Delete a model SQL file from a project copy (golden scenario G5)."""
    model_file = project_dir / "models" / f"{model_name}.sql"
    if model_file.exists():
        model_file.unlink()


def build_project(project_dir: Path, work_dir: Path, name: str) -> DbtBuildResult:
    """Build a dbt project in isolation: dedicated DuckDB file, target and log dirs."""
    project_dir = Path(project_dir)
    work_dir = Path(work_dir)

    side_dir = work_dir / name
    side_dir.mkdir(parents=True, exist_ok=True)
    duckdb_path = side_dir / "demo.duckdb"

    profiles_dir = work_dir / f"profiles_{name}"
    _write_profiles(profiles_dir, duckdb_path)

    target_path = side_dir / "target"
    log_path = side_dir / "logs"

    steps: list[list[str]] = []
    if (project_dir / "packages.yml").exists():
        steps.append(["deps"])
    steps.append(["seed"])
    steps.append(["run"])

    for step in steps:
        try:
            _run_dbt(step, project_dir, target_path, profiles_dir, log_path)
        except FileNotFoundError as exc:
            raise DbtRunnerError(f"Failed to launch dbt: {exc}") from exc

    manifest_path = target_path / "manifest.json"
    if not manifest_path.exists():
        raise DbtRunnerError(
            f"dbt did not produce manifest.json at {manifest_path}"
        )
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))

    return DbtBuildResult(
        project_dir=project_dir,
        manifest_path=manifest_path,
        manifest=manifest,
        duckdb_path=duckdb_path,
    )


def materialize_ref(repo_root: Path, ref: str, destination: Path) -> Path:
    """Export fixture/contract paths from a git ref into ``destination`` (read-only).

    Uses ``git archive``, never mutating the working tree or index. When the ref
    predates the demo scaffold (fixtures/contracts absent), falls back to the
    current working-tree versions so the first comparison stays runnable;
    documented in docs/METRICGUARD_METHOD.md.
    """
    repo_root = Path(repo_root)
    destination = Path(destination)
    paths = ["fixtures/dbt_demo", "contracts"]
    proc = subprocess.run(
        ["git", "archive", "--format=tar", ref, "--", *paths],
        cwd=str(repo_root),
        capture_output=True,
    )
    if proc.returncode == 0:
        destination.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as archive:
            archive.extractall(destination, filter="data")

    scaffold = destination / "fixtures" / "dbt_demo" / "dbt_project.yml"
    if not scaffold.exists():
        print(
            f"[metricguard] ref '{ref}' lacks demo scaffold; "
            "using working-tree fixtures/contracts as baseline"
        )
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(
            repo_root / "fixtures", destination / "fixtures",
            ignore=shutil.ignore_patterns("target", "logs"),
        )
        shutil.copytree(repo_root / "contracts", destination / "contracts")
    return destination
