import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({ fetchAnalysesPage: vi.fn(), onSelectAnalysis: vi.fn() }));

vi.mock("@/lib/api/analyses", () => ({ fetchAnalysesPage: mocks.fetchAnalysesPage }));

import { AnalysisHistory } from "./analysis-history";
import type { Analysis } from "@/lib/api/analyses";

function makeAnalysis(id: string, versionId: string, missingInformation: string): Analysis {
  return {
    id,
    requirement_id: "requirement-1",
    version_id: versionId,
    status: "CONCLUIDA",
    result: {
      summary: `Resumo ${id}`,
      limitations: [],
      quality: [],
      issues: [{
        id: `${id}-issue`,
        type: "OMISSION",
        severity: "MEDIUM",
        evidence: [],
        missing_information: missingInformation,
        description: `Falta definir ${missingInformation}`,
        impact: "Impacto",
        suggestion: "Sugestão",
      }],
      criteria: [],
      risks: [],
      questions: [],
    },
    error: null,
    provider: "fake",
    model_id: "deterministic-analysis-v1",
    prompt_version: "v1",
    schema_version: "v1",
    strategy: "ZERO_SHOT",
    tokens_in: null,
    tokens_out: null,
    latency_ms: 10,
    started_at: "2026-12-06T12:00:00Z",
    finished_at: "2026-12-06T12:00:00Z",
    is_fake: true,
  };
}

const previous = makeAnalysis("analysis-1", "version-1", "Prazo para pagamento");
const current = makeAnalysis("analysis-2", "version-2", "Prazo para pagamento");
previous.result?.issues.push({
  ...previous.result.issues[0],
  id: "previous-only",
  missing_information: "Regra de cancelamento",
  description: "Falta definir Regra de cancelamento",
});
current.result?.issues.push({
  ...current.result.issues[0],
  id: "current-new",
  missing_information: "Forma de reembolso",
  description: "Falta definir Forma de reembolso",
});

describe("AnalysisHistory", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchAnalysesPage.mockResolvedValue({
      items: [current, previous],
      next_cursor: null,
    });
  });

  it("compares adjacent versions and labels exact matches, non-reappearing, and new issues carefully", async () => {
    render(
      <AnalysisHistory
        accessToken="token"
        requirementId="requirement-1"
        currentVersionId="version-2"
        previousVersionId="version-1"
        currentVersionNumber={2}
        versionNumbers={new Map([["version-1", 1], ["version-2", 2]])}
        selectedAnalysisId={null}
        reloadKey={0}
        onSelectAnalysis={mocks.onSelectAnalysis}
      />,
    );

    expect(await screen.findByText("Persistente")).toBeInTheDocument();
    expect(screen.getByText("Novo nesta análise")).toBeInTheDocument();
    expect(screen.getByText(/Não reaparece · possivelmente resolvido/)).toBeInTheDocument();
    expect(screen.getByText(/não confirma que o problema foi resolvido nem que houve melhoria/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Versão 2 · Concluída/ }));
    expect(mocks.onSelectAnalysis).toHaveBeenCalledWith(current);
  });

  it("keeps the empty history state explicit", async () => {
    mocks.fetchAnalysesPage.mockResolvedValue({ items: [], next_cursor: null });
    render(
      <AnalysisHistory
        accessToken="token"
        requirementId="requirement-1"
        currentVersionId="version-1"
        previousVersionId={null}
        currentVersionNumber={1}
        versionNumbers={new Map([["version-1", 1]])}
        selectedAnalysisId={null}
        reloadKey={0}
        onSelectAnalysis={mocks.onSelectAnalysis}
      />,
    );
    expect(await screen.findByText("Este requisito ainda não tem análises.")).toBeInTheDocument();
  });
});
