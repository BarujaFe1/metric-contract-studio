import type { MetricGuardRun } from "@/lib/metricguard-demo";
import { suggestedNextCheck } from "@/lib/metricguard-demo";

export function BlastRadius({ run }: { run: MetricGuardRun }) {
  return (
    <section className="surface p-5 sm:p-6">
      <h2 className="font-display text-xl tracking-tight">
        Blast radius (lineage from dbt manifest)
      </h2>
      <p className="mt-1 text-sm text-[var(--ink-soft)]">
        Downstream assets reachable from changed models, derived by graph
        traversal of the compiled manifest.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        {run.affected_assets.length === 0 ? (
          <span className="rounded-md border border-[var(--line)] px-2 py-1 text-xs text-[var(--ink-faint)]">
            none
          </span>
        ) : (
          run.affected_assets.map((asset) => (
            <span
              key={asset}
              className="rounded-md border border-[var(--line)] bg-[var(--bg-muted)] px-2 py-1 font-mono text-xs"
            >
              {asset}
            </span>
          ))
        )}
      </div>

      <div className="mt-5 rounded-lg border border-[color-mix(in_srgb,var(--info)_30%,transparent)] bg-[var(--info-soft)] p-4">
        <p className="text-xs font-semibold uppercase tracking-wide text-[var(--info)]">
          Suggested next check
        </p>
        <p className="mt-1 text-sm">{suggestedNextCheck(run)}</p>
      </div>
    </section>
  );
}
