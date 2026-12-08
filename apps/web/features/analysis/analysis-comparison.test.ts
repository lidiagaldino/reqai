import { describe, expect, it } from "vitest";

import type { Analysis } from "@/lib/api/analyses";
import { compareAnalysisIssues } from "./analysis-comparison";

const base = {
  id: "analysis",
  requirement_id: "requirement",
  version_id: "version",
  status: "CONCLUIDA" as const,
  error: null,
  provider: "fake",
  model_id: "fake-v1",
  prompt_version: "v1",
  schema_version: "v1",
  strategy: "ZERO_SHOT",
  tokens_in: null,
  tokens_out: null,
  latency_ms: 1,
  started_at: "2026-12-06T12:00:00Z",
  finished_at: "2026-12-06T12:00:00Z",
  is_fake: true,
} satisfies Omit<Analysis, "result">;

function analysis(issues: NonNullable<Analysis["result"]>["issues"]): Analysis {
  return {
    ...base,
    result: {
      summary: "Resumo",
      limitations: [],
      quality: [],
      issues,
      criteria: [],
      risks: [],
      questions: [],
    },
  };
}

function issue(
  id: string,
  missing_information: string,
): NonNullable<Analysis["result"]>["issues"][number] {
  return {
    id,
    type: "OMISSION",
    severity: "MEDIUM",
    evidence: [],
    missing_information,
    description: `Falta: ${missing_information}`,
    impact: "Impacto",
    suggestion: "Sugestão",
  };
}

describe("compareAnalysisIssues", () => {
  it("identifies persistent, not reappeared, and new issues with normalized matching", () => {
    const result = compareAnalysisIssues(
      analysis([issue("old-persistent", "Prazo de pagamento"), issue("old", "Regra de cancelamento")]),
      analysis([issue("new-persistent", "PRAZO DE PAGAMENTO"), issue("new", "Forma de reembolso")]),
    );

    expect(result.map(({ status }) => status)).toEqual([
      "PERSISTENT",
      "NOT_REAPPEARED",
      "NEW",
    ]);
    expect(result[0].issue.id).toBe("new-persistent");
    expect(result[1].issue.id).toBe("old");
    expect(result[2].issue.id).toBe("new");
  });

  it("does not infer a resolution when either analysis has no issues", () => {
    const result = compareAnalysisIssues(
      analysis([issue("old", "Prazo de pagamento")]),
      analysis([]),
    );
    expect(result).toEqual([{ status: "NOT_REAPPEARED", issue: issue("old", "Prazo de pagamento") }]);
  });
});
