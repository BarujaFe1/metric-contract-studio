"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import fanoutRunJson from "@/lib/metricguard-data/fanout-run.json";
import healthyRunJson from "@/lib/metricguard-data/healthy-run.json";
import {
  parseMetricGuardRun,
  type MetricGuardRun,
} from "@/lib/metricguard-demo";
import { BlastRadius } from "@/components/metricguard/BlastRadius";
import { FindingsEvidence } from "@/components/metricguard/FindingsEvidence";
import { MetricDeltaCard } from "@/components/metricguard/MetricDeltaCard";
import { Skeleton } from "@/components/ui/Skeleton";
import { VerdictBanner } from "@/components/metricguard/VerdictBanner";

type ScenarioKey = "healthy" | "fanout";

const SCENARIOS: Array<{
  key: ScenarioKey;
  label: string;
  hint: string;
}> = [
  {
    key: "healthy",
    label: "Baseline healthy",
    hint: "1 row per order · revenue $1,200.00",
  },
  {
    key: "fanout",
    label: "Apply fanout JOIN",
    hint: "customer_tags joined without aggregation · revenue jumps to $2,000.00",
  },
];

function loadScenario(key: ScenarioKey): MetricGuardRun {
  const raw = key === "healthy" ? healthyRunJson : fanoutRunJson;
  return parseMetricGuardRun(raw);
}

export default function GatePage() {
  // Snapshots are static engine output; parsing can only fail if a future
  // engine change breaks the contract — surface that honestly instead of 500s.
  const parsed = useMemo(() => {
    try {
      return {
        healthy: loadScenario("healthy"),
        fanout: loadScenario("fanout"),
        error: null as string | null,
      };
    } catch (error) {
      return {
        healthy: null,
        fanout: null,
        error: error instanceof Error ? error.message : "Unknown snapshot error",
      };
    }
  }, []);

  const [scenario, setScenario] = useState<ScenarioKey>("healthy");
  const [loading, setLoading] = useState(false);

  if (parsed.error || !parsed.healthy || !parsed.fanout) {
    return (
      <div className="surface p-8 text-center">
        <h1 className="font-display text-2xl tracking-tight">
          Snapshot unavailable
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-sm text-[var(--ink-soft)]">
          The embedded MetricGuard snapshot failed validation. This is a bug, not
          your data — the demo ships pre-generated engine output only.
        </p>
        <p className="mt-3 font-mono text-xs text-[var(--ink-faint)]">
          {parsed.error ?? "unknown"}
        </p>
      </div>
    );
  }

  const run = scenario === "healthy" ? parsed.healthy : parsed.fanout;

  function selectScenario(next: ScenarioKey) {
    if (next === scenario) return;
    setLoading(true);
    setScenario(next);
    window.setTimeout(() => setLoading(false), 250);
  }

  return (
    <div className="space-y-6">
      <header className="surface p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--ink-faint)]">
              Portfolio demo · deterministic CI gate
            </p>
            <h1 className="font-display mt-1 text-2xl tracking-tight sm:text-3xl">
              What happens when a JOIN doubles revenue?
            </h1>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">
              The build stays green. Tests keep passing. But{" "}
              <strong>net_revenue</strong> silently reports +66.7% because a new
              customer_tags join fanned orders out (N:1 → N:N). MetricGuard
              blocks the PR with row-level evidence.
            </p>
          </div>
          <Link
            href="/methodology"
            className="rounded-md border border-[var(--line)] px-3 py-2 text-sm text-[var(--ink-soft)] hover:bg-[var(--bg-muted)]"
          >
            Method →
          </Link>
        </div>

        <div
          role="group"
          aria-label="Scenario selector"
          className="mt-4 grid gap-2 sm:grid-cols-2"
        >
          {SCENARIOS.map((item) => {
            const active = item.key === scenario;
            return (
              <button
                key={item.key}
                type="button"
                aria-pressed={active}
                onClick={() => selectScenario(item.key)}
                className={`rounded-lg border px-4 py-3 text-left transition ${
                  active
                    ? "border-[var(--brand)] bg-[var(--brand-soft)]"
                    : "border-[var(--line)] hover:border-[var(--brand)] hover:bg-[var(--bg-muted)]"
                }`}
              >
                <span className="block text-sm font-medium">{item.label}</span>
                <span className="mt-0.5 block text-xs text-[var(--ink-faint)]">
                  {item.hint}
                </span>
              </button>
            );
          })}
        </div>
      </header>

      {loading ? (
        <div className="space-y-4" aria-busy="true" aria-live="polite">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-56 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : (
        <>
          <VerdictBanner run={run} />
          {run.metrics[0] ? <MetricDeltaCard metric={run.metrics[0]} /> : null}
          <FindingsEvidence run={run} />
          <BlastRadius run={run} />
        </>
      )}

      <footer className="rounded-lg border border-[var(--line)] bg-[var(--bg-muted)] p-4 text-xs leading-relaxed text-[var(--ink-faint)]">
        Demo runs on synthetic data generated by the Python engine against the
        dbt/DuckDB fixture project (12 orders · 6 customers). Numbers come from
        committed engine snapshots, not hand-written values. Reproduce locally:
        <code className="mx-1 rounded bg-[var(--bg-elevated)] px-1.5 py-0.5 font-mono">
          uv run metricguard --base &lt;ref&gt;
        </code>
        . Limitations documented in docs/METRICGUARD_METHOD.md.
      </footer>
    </div>
  );
}
