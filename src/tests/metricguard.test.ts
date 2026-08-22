import { describe, expect, it } from "vitest";
import healthyRun from "@/lib/metricguard-data/healthy-run.json";
import fanoutRun from "@/lib/metricguard-data/fanout-run.json";
import {
  blockingCodes,
  duplicateSamples,
  formatCurrency,
  formatSigned,
  grainEvidence,
  parseMetricGuardRun,
  suggestedNextCheck,
} from "@/lib/metricguard-demo";

describe("metricguard snapshot parsing", () => {
  it("parses the real healthy baseline snapshot", () => {
    const run = parseMetricGuardRun(healthyRun);

    expect(run.tool).toBe("metricguard");
    expect(run.verdict).toBe("PASSED");
    expect(run.blocked).toBe(false);
    expect(run.findings).toHaveLength(0);
    expect(run.metrics[0]?.base_value).toBe(1200.0);
    expect(run.metrics[0]?.head_value).toBe(1200.0);
  });

  it("parses the real fanout blocked snapshot", () => {
    const run = parseMetricGuardRun(fanoutRun);

    expect(run.verdict).toBe("BLOCKED");
    expect(run.blocked).toBe(true);
    expect(blockingCodes(run)).toContain("GRAIN_DUPLICATES");
    expect(blockingCodes(run)).toContain("METRIC_DELTA");
  });

  it("rejects unknown shapes with an actionable path", () => {
    expect(() => parseMetricGuardRun({ tool: "something-else" })).toThrowError(
      /Invalid MetricGuard snapshot/,
    );
  });
});

describe("evidence derivation", () => {
  it("extracts duplicated row counts from the grain finding", () => {
    const run = parseMetricGuardRun(fanoutRun);
    const grainFinding = run.findings.find((f) => f.code === "GRAIN_DUPLICATES");

    expect(grainFinding).toBeDefined();
    expect(grainEvidence(grainFinding!)).toEqual({
      duplicatedRows: 6,
      totalRows: 18,
      distinctRows: 12,
    });
    const samples = duplicateSamples(grainFinding!);
    expect(samples.length).toBeGreaterThan(0);
    expect(samples[0]).toHaveProperty("order_id");
    expect(samples[0]).toHaveProperty("rows");
  });

  it("returns null evidence for non-grain findings", () => {
    const run = parseMetricGuardRun(fanoutRun);
    const deltaFinding = run.findings.find((f) => f.code === "METRIC_DELTA")!;

    expect(grainEvidence(deltaFinding)).toBeNull();
  });
});

describe("formatting", () => {
  it("formats currency and signed percentages", () => {
    expect(formatCurrency(1200)).toBe("$1,200.00");
    expect(formatCurrency(null)).toBe("—");
    expect(formatSigned(66.66666666666666, "%")).toBe("+66.67%");
    expect(formatSigned(-800.004)).toBe("-800.00");
    expect(formatSigned(undefined)).toBe("—");
  });
});

describe("suggested next check", () => {
  it("points at aggregation for fanout blocks", () => {
    const run = parseMetricGuardRun(fanoutRun);

    expect(suggestedNextCheck(run)).toMatch(/Aggregate the fanout join/);
  });

  it("stays neutral when the gate passes", () => {
    const run = parseMetricGuardRun(healthyRun);

    expect(suggestedNextCheck(run)).toMatch(/No blocking findings/);
  });
});
