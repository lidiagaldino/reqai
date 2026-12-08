import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { push: vi.fn() },
  auth: { session: { access_token: "verified-token" } },
  workspaces: {
    workspaces: [{ id: "workspace-1", name: "Equipe", role: "OWNER", created_at: "2026-12-05T00:00:00Z" }],
    isLoading: false,
  },
  fetchProjectPage: vi.fn(),
  createProject: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/projects", () => ({
  fetchProjectPage: mocks.fetchProjectPage,
  createProject: mocks.createProject,
}));

import { ProjectListPage } from "./project-list-page";

describe("ProjectListPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchProjectPage.mockResolvedValue({ items: [], next_cursor: null });
    mocks.createProject.mockResolvedValue({
      id: "project-new",
      workspace_id: "workspace-1",
      name: "Checkout",
      context: "Payments",
      revision: 1,
      created_by: "owner-1",
      created_at: "2026-12-05T00:00:00Z",
    });
  });

  it("loads workspace projects and opens the newly created project", async () => {
    render(<ProjectListPage workspaceId="workspace-1" />);
    expect(await screen.findByText(/Nenhum projeto neste workspace/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Nome"), { target: { value: " Checkout " } });
    fireEvent.change(screen.getByLabelText("Contexto de negócio"), { target: { value: " Payments " } });
    fireEvent.click(screen.getByRole("button", { name: "Criar projeto" }));

    await waitFor(() => expect(mocks.createProject).toHaveBeenCalledWith(
      "verified-token",
      "workspace-1",
      { name: "Checkout", context: "Payments" },
    ));
    expect(mocks.router.push).toHaveBeenCalledWith(
      "/workspaces/workspace-1/projects/project-new",
    );
  });

  it("renders server-provided projects as links", async () => {
    mocks.fetchProjectPage.mockResolvedValue({
      items: [{
        id: "project-1",
        workspace_id: "workspace-1",
        name: "Pagamentos",
        revision: 2,
        created_by: "owner-1",
        created_at: "2026-12-05T00:00:00Z",
      }],
      next_cursor: null,
    });
    render(<ProjectListPage workspaceId="workspace-1" />);

    expect(await screen.findByRole("link", { name: /Pagamentos/ })).toHaveAttribute(
      "href",
      "/workspaces/workspace-1/projects/project-1",
    );
  });
});
