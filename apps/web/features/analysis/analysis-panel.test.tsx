import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  createAnalysis: vi.fn(),
  fetchAnalysis: vi.fn(),
  fetchAnalysesPage: vi.fn(),
}));

vi.mock("@/lib/api/analyses", () => ({
  createAnalysis: mocks.createAnalysis,
  fetchAnalysis: mocks.fetchAnalysis,
  fetchAnalysesPage: mocks.fetchAnalysesPage,
}));

import { AnalysisPanel } from "./analysis-panel";
import { ApiRequestError } from "@/lib/api/request";

const analysis = {
  id: "analysis-1",
  requirement_id: "requirement-1",
  version_id: "version-1",
  status: "CONCLUIDA" as const,
  result: {
    summary: "A regra de elegibilidade ainda precisa de esclarecimento.",
    limitations: ["A análise não substitui a revisão da equipe."],
    quality: [
      { dimension: "CLARITY" as const, score: 3, justification: "Há uma expressão ampla.", evidence: [] },
      { dimension: "COMPLETENESS" as const, score: 2, justification: "Falta o prazo.", evidence: [] },
      { dimension: "CONSISTENCY" as const, score: 4, justification: "Não há conflitos aparentes.", evidence: [] },
      { dimension: "TESTABILITY" as const, score: 3, justification: "Uma condição não é mensurável.", evidence: [] },
      { dimension: "ATOMICITY" as const, score: 5, justification: "Há um objetivo principal.", evidence: [] },
    ],
    issues: [{
      id: "I1",
      type: "OMISSION" as const,
      severity: "HIGH" as const,
      evidence: [],
      missing_information: "Prazo de compensação",
      description: "O prazo não foi definido.",
      impact: "A equipe pode implementar prazos diferentes.",
      suggestion: "Definir prazo e regra de contagem.",
    }],
    criteria: [{
      id: "C1",
      title: "Compensar o pagamento",
      given: ["A compra foi autorizada"],
      when: "O pagamento é confirmado",
      then: ["O pedido deve ser atualizado"],
      origin: "INFERRED" as const,
      evidence: [{ source: "story" as const, quote: "pagamento confirmado" }],
      assumptions: ["A autorização já foi concluída"],
      related_issue_ids: ["I1"],
    }],
    risks: [{
      id: "R1",
      category: "BUSINESS" as const,
      description: "Pedido pode ficar em estado incorreto.",
      impact: "Divergência operacional.",
      severity: "MEDIUM" as const,
      justification: "O prazo não está especificado.",
      mitigation: "Definir e documentar o prazo de compensação.",
      related_issue_ids: ["I1"],
    }],
    questions: [{
      id: "Q1",
      issue_ids: ["I1"],
      question: "Qual é o prazo máximo para confirmar o pagamento?",
      blocking_suggested: true,
    }],
  },
  error: null,
  provider: "fake",
  model_id: "deterministic-analysis-v1",
  prompt_version: "v1",
  schema_version: "v1",
  strategy: "ZERO_SHOT",
  tokens_in: null,
  tokens_out: null,
  latency_ms: 42,
  started_at: "2026-12-06T12:00:00Z",
  finished_at: "2026-12-06T12:00:00Z",
  is_fake: true,
};

const props = {
  accessToken: "token",
  requirementId: "requirement-1",
  versionId: "version-1",
  versionNumber: 2,
};

describe("AnalysisPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchAnalysesPage.mockResolvedValue({ items: [], next_cursor: null });
    mocks.fetchAnalysis.mockResolvedValue(analysis);
    mocks.createAnalysis.mockResolvedValue(analysis);
    vi.stubGlobal("crypto", { randomUUID: () => "idempotency-key-for-test" });
  });

  it("starts an analysis and renders all result sections and fake marker", async () => {
    render(<AnalysisPanel {...props} />);
    expect(await screen.findByText("Esta versão ainda não tem análise")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Analisar história" }));

    expect(await screen.findByText("A regra de elegibilidade ainda precisa de esclarecimento.")).toBeInTheDocument();
    expect(screen.getByText("Resultado de desenvolvimento")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Pontos de atenção \(1\)/ })).toBeInTheDocument();
    expect(screen.getByText("O prazo não foi definido.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Critérios de aceite BDD \(1\)/ })).toBeInTheDocument();
    expect(screen.getByText("A compra foi autorizada")).toBeInTheDocument();
    expect(screen.getByText("Inferido")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Riscos e mitigações \(1\)/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Perguntas para esclarecimento \(1\)/ })).toBeInTheDocument();
    expect(screen.getByText("deterministic-analysis-v1")).toBeInTheDocument();
    expect(mocks.createAnalysis).toHaveBeenCalledWith(
      "token",
      "requirement-1",
      "version-1",
      "idempotency-key-for-test",
    );
  });

  it("opens a specific historical analysis by its immutable analysis id", async () => {
    mocks.fetchAnalysis.mockResolvedValue(analysis);
    render(<AnalysisPanel {...props} selectedAnalysisId={analysis.id} />);

    expect(await screen.findByText("A regra de elegibilidade ainda precisa de esclarecimento.")).toBeInTheDocument();
    expect(mocks.fetchAnalysis).toHaveBeenCalledWith("token", "analysis-1");
  });

  it("lets a reviewer answer clarification questions and incorporates only answered items", async () => {
    const incorporate = vi.fn(() => true);
    render(<AnalysisPanel {...props} onIncorporateClarifications={incorporate} />);
    fireEvent.click(await screen.findByRole("button", { name: "Analisar história" }));
    await screen.findByText("A regra de elegibilidade ainda precisa de esclarecimento.");

    fireEvent.change(screen.getByLabelText("Resposta da equipe"), {
      target: { value: "Até 15 minutos após a autorização." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Incorporar respostas no editor" }));

    expect(incorporate).toHaveBeenCalledWith("analysis-1", 2, [{
      questionId: "Q1",
      question: "Qual é o prazo máximo para confirmar o pagamento?",
      answer: "Até 15 minutos após a autorização.",
    }]);
    expect(await screen.findByText("Respostas inseridas no editor. Revise o texto e salve para criar uma nova versão.")).toBeInTheDocument();
  });

  it("explains the daily rate limit returned by the API", async () => {
    mocks.createAnalysis.mockRejectedValue(
      new ApiRequestError(429, "RATE_LIMITED", "The daily analysis limit was reached."),
    );
    render(<AnalysisPanel {...props} />);
    fireEvent.click(await screen.findByRole("button", { name: "Analisar história" }));

    expect(await screen.findByText("O limite diário de análises foi atingido. Tente novamente amanhã.")).toBeInTheDocument();
  });

  it("shows a saved provider timeout and offers an explicit retry", async () => {
    mocks.fetchAnalysesPage.mockResolvedValue({
      items: [{
        ...analysis,
        status: "FALHA",
        result: null,
        error: { code: "LLM_TIMEOUT", message: "Provider timeout." },
      }],
      next_cursor: null,
    });
    render(<AnalysisPanel {...props} />);

    expect(await screen.findByText("Tempo limite excedido")).toBeInTheDocument();
    expect(screen.getByText("O provedor excedeu o tempo limite. Tente novamente quando estiver disponível.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText("A regra de elegibilidade ainda precisa de esclarecimento.")).toBeInTheDocument();
  });

  it.each([
    ["LLM_INVALID_REQUEST", "Parâmetros ou schema recusados", "Gemini recusou os parâmetros ou o schema de saída. O texto da história pode não ser a causa."],
    ["LLM_AUTHENTICATION_FAILED", "Falha na chave de API", "A chave de API do Gemini foi recusada. Confira GEMINI_API_KEY e o projeto associado."],
    ["LLM_ACCESS_DENIED", "Acesso ao Gemini negado", "O projeto da chave não tem acesso ao modelo ou à API do Gemini. Confira as permissões no AI Studio."],
    ["LLM_MODEL_UNAVAILABLE", "Modelo Gemini indisponível", "O modelo Gemini configurado não foi encontrado ou está indisponível. Confira GEMINI_MODEL."],
    ["LLM_REQUEST_REJECTED", "Solicitação recusada pelo Gemini", "Gemini recusou a solicitação por um motivo não classificado. A mensagem não confirma que a história esteja errada."],
  ])("explains sanitized Gemini rejection %s", async (code, title, message) => {
    mocks.fetchAnalysesPage.mockResolvedValue({
      items: [{
        ...analysis,
        status: "FALHA",
        result: null,
        error: { code, message: "Sanitized provider response." },
      }],
      next_cursor: null,
    });
    render(<AnalysisPanel {...props} />);

    expect(await screen.findByText(title)).toBeInTheDocument();
    expect(screen.getByText(message)).toBeInTheDocument();
  });

  it.each([
    ["LLM_OUTPUT_INCOMPLETE", "Resposta interrompida", "Gemini interrompeu a resposta antes de concluí-la. Confira MAX_OUTPUT_TOKENS; aumentar esse valor pode consumir mais tokens."],
    ["LLM_OUTPUT_SCHEMA_INVALID", "Formato da resposta inválido", "A saída recebida não correspondeu ao formato esperado. O conteúdo bruto foi descartado por segurança."],
    ["LLM_OUTPUT_EVIDENCE_INVALID", "Evidência não confirmada", "A análise trouxe evidência que não aparece literalmente nesta versão do requisito."],
  ])("explains structured output failure %s", async (code, title, message) => {
    mocks.fetchAnalysesPage.mockResolvedValue({
      items: [{
        ...analysis,
        status: "FALHA",
        result: null,
        error: { code, message: "Sanitized provider response." },
      }],
      next_cursor: null,
    });
    render(<AnalysisPanel {...props} />);

    expect(await screen.findByText(title)).toBeInTheDocument();
    expect(screen.getByText(message)).toBeInTheDocument();
  });

  it("polls an existing processing analysis and keeps duplicate actions disabled", async () => {
    mocks.fetchAnalysesPage.mockResolvedValue({
      items: [{ ...analysis, status: "PROCESSANDO", result: null }],
      next_cursor: null,
    });
    render(<AnalysisPanel {...props} />);

    expect(await screen.findByText("A análise desta versão ainda está em processamento.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Em processamento/ })).toBeDisabled();
  });

  it("keeps the request in a loading state until the API responds", async () => {
    let complete: ((value: typeof analysis) => void) | undefined;
    mocks.createAnalysis.mockImplementation(() => new Promise((resolve) => {
      complete = resolve as (value: typeof analysis) => void;
    }));
    render(<AnalysisPanel {...props} />);
    fireEvent.click(await screen.findByRole("button", { name: "Analisar história" }));
    expect(screen.getByRole("button", { name: /Analisando/ })).toBeDisabled();
    complete?.(analysis);
    await waitFor(() => expect(screen.getByText("Resultado de desenvolvimento")).toBeInTheDocument());
  });
});
