"""Command-line entrypoint for the MetricGuard deterministic gate."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from .compare import compare_projects
from .contracts import ComparisonResult, load_contracts
from .dbt_runner import build_project, materialize_ref
from .report import render_json, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="metricguard",
        description=(
            "Deterministic CI gate: builds the dbt demo project at a base ref and "
            "the current head, then enforces metric contracts."
        ),
    )
    parser.add_argument(
        "--repo-root", type=Path, default=None, help="git repository root (default: auto-detect)"
    )
    parser.add_argument(
        "--project",
        default="fixtures/dbt_demo",
        help="dbt project path relative to repo root used as head side",
    )
    parser.add_argument(
        "--contracts",
        default="contracts/metrics.yml",
        help="contract file path relative to repo root (head version governs)",
    )
    parser.add_argument("--base", required=True, help="git ref for the baseline side")
    parser.add_argument("--head-ref-label", default="HEAD", help="label for reports")
    parser.add_argument(
        "--head-project-dir",
        type=Path,
        default=None,
        help="explicit dbt project dir for head (overrides --project)",
    )
    parser.add_argument("--work-dir", type=Path, default=None)
    parser.add_argument("--output-md", type=Path, default=None)
    parser.add_argument("--output-json", type=Path, default=None)
    return parser


def _git_repo_root(start: Path) -> Path:
    proc = subprocess.run(
        ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"not inside a git repository: {start}")
    return Path(proc.stdout.strip())


def _execute(args: argparse.Namespace) -> ComparisonResult:
    repo_root = args.repo_root or _git_repo_root(Path.cwd())
    work_dir = args.work_dir or Path(tempfile.mkdtemp(prefix="metricguard-run-"))
    work_dir.mkdir(parents=True, exist_ok=True)

    base_src = materialize_ref(repo_root, args.base, work_dir / "base-src")
    base_project = base_src / "fixtures" / "dbt_demo"
    head_project = args.head_project_dir or (repo_root / args.project)

    contracts = load_contracts(repo_root / args.contracts)

    base_build = build_project(base_project, work_dir, "base")
    head_build = build_project(head_project, work_dir, "head")

    return compare_projects(contracts, base_build, head_build, args.base, args.head_ref_label)


def run_command(args: argparse.Namespace) -> int:
    # Windows consoles default to legacy codepages; reports contain UTF-8 glyphs.
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # pragma: no cover - exotic stream wrappers
            pass

    result = _execute(args)

    markdown = render_markdown(result)
    payload = render_json(result)

    if args.output_md is not None:
        output_md = Path(args.output_md)
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text(markdown, encoding="utf-8")
    if args.output_json is not None:
        output_json = Path(args.output_json)
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(payload, encoding="utf-8")

    print(markdown)
    return 1 if result.blocked else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run_command(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
