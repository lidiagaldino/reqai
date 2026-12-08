import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { push: vi.fn() },
  auth: { session: { access_token: "verified-token" } },
  workspaces: {
    workspaces: [{ id: "workspace-1", name: "Equipe", role: "OWNER" as "OWNER" | "MEMBER", created_at: "2026-12-05T00:00:00Z" }],
    isLoading: false,
  },
  fetchProject: vi.fn(),
  updateProject: vi.fn(),
  deleteProject: vi.fn(),
  fetchRequirementPage: vi.fn(),
  createRequirement: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/projects", () => ({
  fetchProject: mocks.fetchProject,
  updateProject: mocks.updateProject,
  deleteProject: mocks.deleteProject,
}));
vi.mock("@/lib/api/requirements", () => ({
  fetchRequirementPage: mocks.fetchRequirementPage,
  createRequirement: mocks.createRequirement,
}));

import { ProjectDetailPage } from "./project-detail-page";

const project = {
  id: "project-1",
  workspace_id: "workspace-1",
  name: "Pagamentos",
  context: "Checkout web",
  revision: 1,
  created_by: "owner-1",
  created_at: "2026-12-05T00:00:00Z",
};

describe("ProjectDetailPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.workspaces.workspaces[0].role = "OWNER";
    mocks.fetchProject.mockResolvedValue(project);
    mocks.updateProject.mockImplementation(async (_token, _id, input) => ({ ...project, ...input, revision: 2 }));
    mocks.deleteProject.mockResolvedValue(undefined);
    mocks.fetchRequirementPage.mockResolvedValue({ items: [], next_cursor: null });
    mocks.createRequirement.mockResolvedValue({
      id: "requirement-new",
      project_id: "project-1",
      state: "DRAFT",
      revision: 1,
      current_version: { id: "version-1", number: 1 },
    });
  });

  it("searches and filters the paginated requirement list", async () => {
    render(<ProjectDetailPage workspaceId="workspace-1" projectId="project-1" />);
    await screen.findByRole("heading", { name: "Pagamentos" });

    fireEvent.change(screen.getByLabelText("Pesquisar histórias"), { target: { value: "login" } });
    fireEvent.click(screen.getByRole("button", { name: "Pesquisar" }));
    await waitFor(() => expect(mocks.fetchRequirementPage).toHaveBeenLastCalledWith(
      "verified-token",
      "project-1",
      { q: "login", state: undefined, limit: 20, cursor: undefined },
    ));

    fireEvent.change(screen.getByLabelText("Estado"), { target: { value: "DRAFT" } });
    await waitFor(() => expect(mocks.fetchRequirementPage).toHaveBeenLastCalledWith(
      "verified-token",
      "project-1",
      { q: "login", state: "DRAFT", limit: 20, cursor: undefined },
    ));
  });

  it("saves business context with the current project revision", async () => {
    render(<ProjectDetailPage workspaceId="workspace-1" projectId="project-1" />);
    await screen.findByRole("heading", { name: "Pagamentos" });
    fireEvent.change(screen.getByLabelText("Contexto de negócio"), {
      target: { value: "Contexto atualizado" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Salvar projeto" }));

    await waitFor(() => expect(mocks.updateProject).toHaveBeenCalledWith(
      "verified-token",
      "project-1",
      { name: "Pagamentos", context: "Contexto atualizado", revision: 1 },
    ));
  });

  it("creates a story then opens its immutable version editor", async () => {
    render(<ProjectDetailPage workspaceId="workspace-1" projectId="project-1" />);
    await screen.findByRole("heading", { name: "Pagamentos" });
    fireEvent.change(screen.getByLabelText("Título"), { target: { value: "Acesso" } });
    fireEvent.change(screen.getByLabelText("História"), { target: { value: "Como pessoa, quero entrar." } });
    fireEvent.click(screen.getByRole("button", { name: "Criar história" }));

    await waitFor(() => expect(mocks.createRequirement).toHaveBeenCalledWith(
      "verified-token",
      "project-1",
      { title: "Acesso", story: "Como pessoa, quero entrar." },
    ));
    expect(mocks.router.push).toHaveBeenCalledWith(
      "/workspaces/workspace-1/projects/project-1/requirements/requirement-new",
    );
  });

  it("confirms logical project deletion and returns to the project list", async () => {
    render(<ProjectDetailPage workspaceId="workspace-1" projectId="project-1" />);
    await screen.findByRole("heading", { name: "Pagamentos" });
    fireEvent.click(screen.getByRole("button", { name: "Excluir projeto" }));
    expect(screen.getByText(/Histórias e versões serão preservadas/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Confirmar exclusão" }));

    await waitFor(() => expect(mocks.deleteProject).toHaveBeenCalledWith(
      "verified-token",
      "project-1",
    ));
    expect(mocks.router.push).toHaveBeenCalledWith("/workspaces/workspace-1/projects");
  });

  it("does not offer project deletion to a workspace member", async () => {
    mocks.workspaces.workspaces[0].role = "MEMBER";
    render(<ProjectDetailPage workspaceId="workspace-1" projectId="project-1" />);
    await screen.findByRole("heading", { name: "Pagamentos" });

    expect(screen.queryByRole("button", { name: "Excluir projeto" })).not.toBeInTheDocument();
  });
});
