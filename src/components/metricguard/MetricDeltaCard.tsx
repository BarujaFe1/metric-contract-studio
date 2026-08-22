import type { MetricEvaluation } from "@/lib/metricguard-demo";
import { formatCurrency, formatSigned } from "@/lib/metricguard-demo";

export function MetricDeltaCard({ metric }: { metric: MetricEvaluation }) {
  const breach = metric.status === "breach";
  const pct = metric.relative_delta_pct;

  return (
    <section className="surface p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-xl tracking-tight">{metric.name}</h2>
          <p className="mt-1 font-mono text-xs text-[var(--ink-faint)]">
            {metric.model}
            {metric.grain && metric.grain.length > 0
              ? ` · grain: ${metric.grain.join(", ")}`
              : ""}
          </p>
        </div>
        <span
          className={`inline-flex items-center rounded-md px-2.5 py-1 text-xs font-semibold uppercase ${
            breach
              ? "bg-[var(--critical-soft)] text-[var(--critical)]"
              : "bg-[var(--ready-soft)] text-[var(--ready)]"
          }`}
        >
          {metric.status}
        </span>
      </div>

      <div className="mt-5 grid items-end gap-4 sm:grid-cols-[1fr_auto_1fr]">
        <div className="rounded-lg border border-[var(--line)] bg-[var(--bg-muted)] p-4">
          <p className="text-xs uppercase tracking-wide text-[var(--ink-faint)]">
            base
          </p>
          <p className="font-display mt-1 text-3xl tracking-tight">
            {formatCurrency(metric.base_value)}
          </p>
        </div>
        <div aria-hidden className="pb-2 text-center text-2xl text-[var(--ink-faint)]">
          →
        </div>
        <div
          className={`rounded-lg border p-4 ${
            breach
              ? "border-[color-mix(in_srgb,var(--critical)_35%,transparent)] bg-[var(--critical-soft)]"
              : "border-[color-mix(in_srgb,var(--ready)_30%,transparent)] bg-[var(--ready-soft)]"
          }`}
        >
          <p className="text-xs uppercase tracking-wide text-[var(--ink-faint)]">
            head
          </p>
          <p className="font-display mt-1 text-3xl tracking-tight">
            {formatCurrency(metric.head_value)}
          </p>
        </div>
      </div>

      <dl className="mt-4 grid gap-2 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-[var(--ink-faint)]">absolute delta</dt>
          <dd className="font-mono">{formatSigned(metric.absolute_delta)}</dd>
        </div>
        <div>
          <dt className="text-[var(--ink-faint)]">relative delta</dt>
          <dd className="font-mono">{formatSigned(pct, "%")}</dd>
        </div>
        <div>
          <dt className="text-[var(--ink-faint)]">tolerances</dt>
          <dd className="font-mono">
            ±{metric.absolute_tolerance ?? "∞"} · ±
            {metric.relative_tolerance_pct ?? "∞"}%
          </dd>
        </div>
      </dl>

      {breach ? (
        <p className="mt-4 rounded-md bg-[var(--critical-soft)] px-3 py-2 text-sm text-[var(--critical)]">
          Gate rule: every configured tolerance must be exceeded to block — this
          run exceeded both.
        </p>
      ) : (
        <p className="mt-4 rounded-md bg-[var(--ready-soft)] px-3 py-2 text-sm text-[var(--ready)]">
          Within contracted tolerances.
        </p>
      )}
    </section>
  );
}
