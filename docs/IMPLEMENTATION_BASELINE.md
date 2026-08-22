# Implementation Baseline — MetricGuard CI

**Date:** 2026-08-22 · Branch: `feat/metricguard-ci` · Base SHA: `e6d0920` (post-recovery main)

## Revalidation vs context pack

The pack's reference HEAD `f75b106` matched remote `main` exactly at start.
Divergence found: two stranded branches (`feat/contract-governance-demo`,
`chore/portfolio-quality-pass`) contained finished, never-merged work that the
pack's reuse-first policy required recovering.

## What was recovered (PR #1, merge commit on main)

From `feat/contract-governance-demo` (3 commits, validated locally before merge):

- `.github/workflows/ci.yml` + `typecheck`/`quality` scripts (first CI this repo had)
- Zod-as-persistence-boundary storage hardening
- Contract versioning + governance-field diff (`contract-diff.ts`, `contract-versions.ts`)
- Local review/approval workflow UI
- dbt/MetricFlow-style YAML export (`dbt-export.ts`) — documentation template
- Conversion-conflict case page + docs suite (ARCHITECTURE, TESTING, AUDIT_REPORT…)

Conflicts: only `README.md` (main had advanced with bilingual portfolio
template). Resolution kept the bilingual structure and added now-true facts.
Quality gate ran green on the merged tree before pushing.

## What was built new (this branch)

| Area | Files | Notes |
| --- | --- | --- |
| Python engine | `engine/src/metricguard/{contracts,dbt_runner,compare,lineage,report,cli}.py` | deterministic gate; canonical Finding/ComparisonResult dataclasses preserved from spec |
| Engine tests | `engine/tests/*` | 52 tests: unit + integration (real dbt/DuckDB) + goldens G1–G6 + mutation sanity |
| Contracts | `contracts/metrics.yml` | canonical example from design spec |
| Fixtures | `fixtures/dbt_demo/**`, `fixtures/scenarios/*.sql` | synthetic 12-order dataset; scenarios carry `-- model:` directive headers |
| Workflow | `.github/workflows/metricguard.yml` | PR gate + artifacts + comment upsert; no secrets; `pull_request` only |
| UI | `src/app/gate`, `src/components/metricguard/*`, `src/lib/metricguard-demo.ts` | renders committed engine snapshots (real output, typed via Zod) |

## Divergences from pack paths (contracts preserved)

- `fixtures/scenarios/fanout_bad.sql` stays top-level per pack, but each
  scenario file declares its target model in a `-- model:` header instead of
  relying on filename conventions.
- Golden scenario G5 (removed model) is exercised by deleting the model file
  in a project copy rather than shipping a "removed" fixture variant.
- Engine lives under `engine/` exactly as specified; CLI is single-command
  (`metricguard --base <ref>`) rather than subcommand-based.

## Test counts (factual)

- Before: 20 Vitest tests (recovered main) · 0 Python tests · no CI on main
- After: 28 Vitest tests (+8 for snapshot layer) · 52 pytest tests
- Golden G1–G6 all green locally against real dbt-core 1.12.3 / DuckDB 1.5.5 builds
