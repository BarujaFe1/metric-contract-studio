import type { MetricGuardRun } from "@/lib/metricguard-demo";

const VERDICT_STYLES: Record<MetricGuardRun["verdict"], string> = {
  BLOCKED:
    "border-[color-mix(in_srgb,var(--critical)_35%,transparent)] bg-[var(--critical-soft)] text-[var(--critical)]",
  WARN:
    "border-[color-mix(in_srgb,var(--warning)_35%,transparent)] bg-[var(--warning-soft)] text-[var(--warning)]",
  PASSED:
    "border-[color-mix(in_srgb,var(--ready)_35%,transparent)] bg-[var(--ready-soft)] text-[var(--ready)]",
};

const VERDICT_COPY: Record<MetricGuardRun["verdict"], string> = {
  BLOCKED: "PR blocked — deterministic contract violation",
  WARN: "Warnings found — merge allowed, review recommended",
  PASSED: "All contracted checks passed",
};

export function VerdictBanner({ run }: { run: MetricGuardRun }) {
  return (
    <section
      role="status"
      aria-live="polite"
      className={`rounded-xl border px-5 py-6 ${VERDICT_STYLES[run.verdict]}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em]">
            MetricGuard CI · {run.verdict}
          </p>
          <h1 className="font-display mt-1 text-2xl tracking-tight sm:text-3xl">
            {VERDICT_COPY[run.verdict]}
          </h1>
        </div>
        <p className="font-mono text-xs opacity-80">
          base <strong>{run.base_ref}</strong> → head{" "}
          <strong>{run.head_ref}</strong>
        </p>
      </div>
      <p className="mt-3 text-sm opacity-80">
        Deterministic engine v{run.version} · dbt + DuckDB comparison · no LLM
        required for this verdict.
      </p>
    </section>
  );
}
