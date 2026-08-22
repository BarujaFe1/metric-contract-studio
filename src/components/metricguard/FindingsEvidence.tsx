import type { MetricGuardRun } from "@/lib/metricguard-demo";
import { duplicateSamples, grainEvidence } from "@/lib/metricguard-demo";

const SEVERITY_CHIP: Record<string, string> = {
  blocking: "bg-[var(--critical-soft)] text-[var(--critical)]",
  warning: "bg-[var(--warning-soft)] text-[var(--warning)]",
  info: "bg-[var(--info-soft)] text-[var(--info)]",
};

export function FindingsEvidence({ run }: { run: MetricGuardRun }) {
  if (run.findings.length === 0) {
    return (
      <section className="surface p-5 sm:p-6">
        <h2 className="font-display text-xl tracking-tight">Findings</h2>
        <p className="mt-2 rounded-md bg-[var(--ready-soft)] px-3 py-2 text-sm text-[var(--ready)]">
          No findings — grain unique, metric within tolerances.
        </p>
      </section>
    );
  }

  return (
    <section className="surface p-5 sm:p-6">
      <h2 className="font-display text-xl tracking-tight">Findings</h2>
      <div className="mt-4 space-y-4">
        {run.findings.map((finding) => {
          const grain = grainEvidence(finding);
          const samples = duplicateSamples(finding);
          return (
            <article
              key={`${finding.code}-${finding.asset}`}
              className="rounded-lg border border-[var(--line)] bg-[var(--bg-elevated)] p-4"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold uppercase ${SEVERITY_CHIP[finding.severity]}`}
                >
                  {finding.severity}
                </span>
                <span className="font-mono text-sm font-medium">
                  {finding.code}
                </span>
                <span className="text-xs text-[var(--ink-faint)]">
                  · {finding.asset}
                </span>
              </div>

              <p className="mt-2 text-sm leading-relaxed">{finding.message}</p>

              {grain ? (
                <div className="mt-3 overflow-hidden rounded-md border border-[var(--line)]">
                  <table className="w-full text-left text-sm">
                    <caption className="sr-only">
                      Duplicated grain keys sample
                    </caption>
                    <thead className="bg-[var(--bg-muted)] text-xs uppercase tracking-wide text-[var(--ink-faint)]">
                      <tr>
                        <th scope="col" className="px-3 py-2">
                          order_id
                        </th>
                        <th scope="col" className="px-3 py-2">
                          rows
                        </th>
                      </tr>
                    </thead>
                    <tbody className="font-mono">
                      {samples.map((sample) => (
                        <tr
                          key={sample.order_id}
                          className="border-t border-[var(--line)]"
                        >
                          <td className="px-3 py-1.5">{sample.order_id}</td>
                          <td className="px-3 py-1.5">{sample.rows}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="border-t border-[var(--line)] bg-[var(--warning-soft)] px-3 py-2 text-xs text-[var(--warning)]">
                    Likely cause: {String(grainEvidenceCause(finding))}
                    — a valid JOIN duplicated orders (N:1 → N:N).
                  </p>
                </div>
              ) : null}

              <details className="mt-3">
                <summary className="cursor-pointer text-xs font-medium text-[var(--ink-faint)] hover:text-[var(--ink)]">
                  Evidence (engine JSON)
                </summary>
                <pre className="mt-2 max-h-64 overflow-auto rounded-md bg-[#101820] p-3 font-mono text-xs leading-relaxed text-[#cfe3dc]">
                  {JSON.stringify(finding.evidence, null, 2)}
                </pre>
              </details>
            </article>
          );
        })}
      </div>
    </section>
  );
}

function grainEvidenceCause(finding: { evidence: Record<string, unknown> }): string {
  const cause = finding.evidence["likely_cause"];
  return typeof cause === "string" ? cause : "fanout join";
}
