# MetricGuard CI — Method

**Date:** 2026-08-22 · Engine: `engine/` (Python 3.12, dbt-core 1.12 + dbt-duckdb, Pydantic/PyYAML)

MetricGuard is a **deterministic CI gate**: it builds the same dbt project at a
base ref and at the current head, then enforces metric contracts written in
YAML. Every blocking decision is reproducible from inputs alone — no LLM, no
network service, no heuristics that cannot be printed as evidence.

## The problem it demonstrates

```sql
-- valid SQL, green build, tests pass
select o.*, t.tag
from stg_orders o
left join customer_tags t using (customer_id)
```

If `customer_tags` has multiple rows per customer, every order duplicates.
`net_revenue` jumps from $1,200.00 to $2,000.00 (+66.7%). Nothing fails:
the build succeeds and dashboards silently disagree with finance.

## Contract schema (`contracts/metrics.yml`)

```yaml
version: 1
metrics:
  - name: net_revenue        # gate label
    owner: analytics          # who is paged/reviewed
    semantic_metric: revenue  # column summed in the model output
    model: mart_revenue       # dbt model under contract
    grain: [order_id]         # uniqueness contract
    absolute_tolerance: 100.0 # currency units
    relative_tolerance_pct: 2.0
    severity: blocking        # blocking | warning | info
```

## Tolerance semantics (documented decision)

For base value `B`, head value `H`:

- `absolute_delta = H − B`
- `relative_delta_pct = (H − B) / |B| × 100` (undefined when `B = 0`; an
  undefined ratio counts as *exceeded* for the relative rule when `H ≠ B`)
- **All configured thresholds must be exceeded for the metric to breach.**
  If only one threshold is configured, it governs alone. With none configured,
  deltas are reported but never gate.

Rationale: the all-thresholds rule is conservative — it blocks only changes
that are significant in both absolute and relative terms, keeping noisy drift
out of the blocking set. The trade-off is documented here so reviewers can
challenge semantics, not discover them.

## Finding codes

| Code | Default severity | Fires when |
| --- | --- | --- |
| `GRAIN_DUPLICATES` | contract severity | head output has more rows than distinct grain keys |
| `METRIC_DELTA` | contract severity | delta breaches tolerance policy |
| `SHAPE_MISMATCH` | blocking (fixed) | contracted columns missing from model output |
| `MODEL_MISSING` | warning (fixed) | contracted model absent in head (golden G5) |
| `NEW_IN_HEAD` / `MODEL_ABSENT_IN_BOTH` | info (fixed) | no baseline comparison possible |

Exit code is `1` **only** when at least one `blocking` finding exists.
Warnings never block; they are visible in the PR report.

## Pipeline

1. `materialize_ref` exports `fixtures/dbt_demo` + `contracts` from the base
   ref via `git archive` (read-only). If the ref predates the demo scaffold,
   the working-tree scaffold is used as baseline (logged; keeps first runs
   runnable).
2. `build_project` runs `dbt seed && dbt run` twice in isolation — one DuckDB
   file, target dir and profiles per side. Telemetry disabled.
3. `compare_projects` reads both manifests, checks shape, grain uniqueness
   (with duplicate samples), sums the semantic column on both sides, evaluates
   tolerances, and derives blast radius via BFS over the manifest child map.
4. `report` renders byte-stable Markdown/JSON (sorted findings, sorted keys,
   no timestamps).
5. CLI prints Markdown, writes files, exits by policy.

Golden scenarios G1–G6 pin this pipeline against real dbt/DuckDB builds
(`engine/tests/test_golden_scenarios.py`). Mutation-sanity tests prove the two
critical checks actually gate: neutering grain or delta evaluation flips the
verdicts they protect.

## Security boundaries

- Workflow uses `pull_request` (**never** `pull_request_target`) and no
  secrets beyond the auto-injected, read-scoped `GITHUB_TOKEN`.
- PR SQL executes inside an ephemeral GitHub runner against a local DuckDB
  file — no warehouse credentials exist in this repo's CI context.
- Demo data is fully synthetic (12 orders, 6 customers, invented tags).

## Honest limitations

- One warehouse dialect (DuckDB), one demo project; production use needs
  adapter coverage and multi-project config.
- Metric value = `SUM(column)`: ratio metrics need numerator/denominator
  columns modeled explicitly before contracting.
- Lineage blast radius is manifest-derived (dbt DAG), not column-level.
- The `/gate` UI renders committed engine snapshots of golden scenarios —
  it does not execute dbt in your browser.
- Tolerance policy (all-thresholds rule) is one defensible choice among
  several; it is documented, tested, and deliberately conservative.
