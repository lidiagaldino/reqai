import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError } from "@/lib/api/request";

const mocks = vi.hoisted(() => ({
  auth: { session: { access_token: "verified-token" } },
  workspaces: {
    workspaces: [{ id: "workspace-1", name: "Equipe", role: "OWNER", created_at: "2026-12-05T00:00:00Z" }],
    isLoading: false,
  },
  fetchProject: vi.fn(),
  fetchRequirement: vi.fn(),
  fetchRequirementVersionsPage: vi.fn(),
  updateRequirement: vi.fn(),
  fetchAnalysesPage: vi.fn(),
  fetchAnalysis: vi.fn(),
  createAnalysis: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/projects", () => ({ fetchProject: mocks.fetchProject }));
vi.mock("@/lib/api/requirements", () => ({
  fetchRequirement: mocks.fetchRequirement,
  fetchRequirementVersionsPage: mocks.fetchRequirementVersionsPage,
  updateRequirement: mocks.updateRequirement,
}));
vi.mock("@/lib/api/analyses", () => ({
  fetchAnalysis: mocks.fetchAnalysis,
  fetchAnalysesPage: mocks.fetchAnalysesPage,
  createAnalysis: mocks.createAnalysis,
}));

import { RequirementDetailPage } from "./requirement-detail-page";

const versionOne = {
  id: "version-1",
  requirement_id: "requirement-1",
  number: 1,
  title: "Entrar na conta",
  story: "Como cliente, quero entrar com minha senha.",
  context_snapshot: "Loja virtual",
  content_hash: "a".repeat(64),
  created_by: "owner-1",
  author_email: "owner@example.com",
  created_at: "2026-12-05T00:00:00Z",
};

const versionTwo = {
  ...versionOne,
  id: "version-2",
  number: 2,
  title: "Acessar minha conta",
  story: "Como cliente, quero acessar minha conta com minha senha.",
  author_email: "member@example.com",
  created_at: "2026-12-06T00:00:00Z",
};

const requirementOne = {
  id: "requirement-1",
  project_id: "project-1",
  state: "DRAFT",
  revision: 1,
  current_version: versionOne,
  created_by: "owner-1",
  created_at: versionOne.created_at,
};

const requirementTwo = { ...requirementOne, revision: 2, current_version: versionTwo };
const clarificationAnalysis = {
  id: "analysis-1",
  requirement_id: "requirement-1",
  version_id: "version-1",
  status: "CONCLUIDA",
  result: {
    summary: "A história precisa de um prazo.",
    limitations: [],
    quality: [],
    issues: [],
    criteria: [],
    risks: [],
    questions: [{
      id: "Q1",
      issue_ids: [],
      question: "Qual é o prazo máximo para concluir a ação?",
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
  latency_ms: 10,
  started_at: versionOne.created_at,
  finished_at: versionOne.created_at,
  is_fake: true,
} as const;

describe("RequirementDetailPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("crypto", { randomUUID: () => "analysis-idempotency-test" });
    mocks.fetchProject.mockResolvedValue({
      id: "project-1",
      workspace_id: "workspace-1",
      name: "Loja",
      context: "Loja virtual",
      revision: 1,
      created_by: "owner-1",
      created_at: versionOne.created_at,
    });
    mocks.fetchRequirement.mockResolvedValue(requirementOne);
    mocks.fetchRequirementVersionsPage.mockResolvedValue({ items: [versionOne], next_cursor: null });
    mocks.updateRequirement.mockResolvedValue(requirementTwo);
    mocks.fetchAnalysesPage.mockResolvedValue({ items: [], next_cursor: null });
    mocks.fetchAnalysis.mockResolvedValue(clarificationAnalysis);
    mocks.createAnalysis.mockResolvedValue(clarificationAnalysis);
  });

  it("shows the version author and allows reading an earlier immutable snapshot", async () => {
    render(
      <RequirementDetailPage
        workspaceId="workspace-1"
        projectId="project-1"
        requirementId="requirement-1"
      />,
    );
    expect(await screen.findByRole("heading", { name: "Entrar na conta" })).toBeInTheDocument();
    expect(screen.getAllByText(/owner@example.com/)).toHaveLength(2);
    fireEvent.click(screen.getByRole("button", { name: /Versão 1/ }));
    expect(screen.getByRole("heading", { name: "Versão 1: Entrar na conta" })).toBeInTheDocument();
    expect(screen.getByText("Loja virtual")).toBeInTheDocument();
  });

  it("saves an edit against the current version and shows the new version", async () => {
    render(
      <RequirementDetailPage
        workspaceId="workspace-1"
        projectId="project-1"
        requirementId="requirement-1"
      />,
    );
    await screen.findByRole("heading", { name: "Entrar na conta" });
    fireEvent.change(screen.getByLabelText("Título"), { target: { value: versionTwo.title } });
    fireEvent.change(screen.getByLabelText("História de usuário"), {
      target: { value: versionTwo.story },
    });
    fireEvent.click(screen.getByRole("button", { name: "Salvar história" }));

    await waitFor(() => expect(mocks.updateRequirement).toHaveBeenCalledWith(
      "verified-token",
      "requirement-1",
      {
        title: versionTwo.title,
        story: versionTwo.story,
        baseVersionId: "version-1",
        revision: 1,
      },
    ));
    expect(await screen.findByRole("heading", { name: "Versão 2: Acessar minha conta" })).toBeInTheDocument();
  });

  it("preserves the draft when the API reports a stale revision", async () => {
    mocks.updateRequirement.mockRejectedValueOnce(
      new ApiRequestError(409, "VERSION_CONFLICT", "Refresh the current version."),
    );
    render(
      <RequirementDetailPage
        workspaceId="workspace-1"
        projectId="project-1"
        requirementId="requirement-1"
      />,
    );
    await screen.findByRole("heading", { name: "Entrar na conta" });
    fireEvent.change(screen.getByLabelText("Título"), { target: { value: "Rascunho local" } });
    fireEvent.change(screen.getByLabelText("História de usuário"), {
      target: { value: "Como cliente, quero manter meu rascunho." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Salvar história" }));

    expect(await screen.findByText(/Seu texto permanece no editor/)).toBeInTheDocument();
    expect(screen.getByLabelText("Título")).toHaveValue("Rascunho local");
    expect(screen.getByLabelText("História de usuário")).toHaveValue(
      "Como cliente, quero manter meu rascunho.",
    );
  });

  it("adds a human clarification to the draft and saves it as a new-version edit", async () => {
    render(
      <RequirementDetailPage
        workspaceId="workspace-1"
        projectId="project-1"
        requirementId="requirement-1"
      />,
    );
    await screen.findByRole("heading", { name: "Entrar na conta" });
    const analyzeButton = await screen.findByRole("button", { name: "Analisar história" });
    await waitFor(() => expect(analyzeButton).toBeEnabled());
    fireEvent.click(analyzeButton);
    await screen.findByText("A história precisa de um prazo.");
    fireEvent.change(screen.getByLabelText("Resposta da equipe"), {
      target: { value: "Em até 15 minutos." },
    });
    await waitFor(() => expect(screen.getByRole("button", { name: "Incorporar respostas no editor" })).toBeEnabled());
    fireEvent.click(screen.getByRole("button", { name: "Incorporar respostas no editor" }));

    const editor = screen.getByLabelText("História de usuário") as HTMLTextAreaElement;
    expect(editor.value).toContain("Esclarecimentos da equipe (análise analysis-1, versão 1):");
    expect(editor.value).toContain("Resposta: Em até 15 minutos.");
    fireEvent.click(screen.getByRole("button", { name: "Salvar história" }));

    await waitFor(() => expect(mocks.updateRequirement).toHaveBeenCalledWith(
      "verified-token",
      "requirement-1",
      expect.objectContaining({
        story: expect.stringContaining("Resposta: Em até 15 minutos."),
        baseVersionId: "version-1",
        revision: 1,
      }),
    ));
  });
});
