import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { push: vi.fn() },
  auth: { session: { access_token: "verified-token" } },
  workspaces: {
    workspaces: [],
    isLoading: false,
    error: null as string | null,
    refreshWorkspaces: vi.fn<() => Promise<unknown[]>>(),
    selectWorkspace: vi.fn(() => true),
  },
  createWorkspace: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/workspaces", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/workspaces")>();
  return { ...actual, createWorkspace: mocks.createWorkspace };
});

import { WorkspaceListPage } from "./workspace-list-page";

describe("WorkspaceListPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.workspaces.workspaces = [];
    mocks.workspaces.isLoading = false;
    mocks.workspaces.error = null;
    mocks.workspaces.refreshWorkspaces.mockResolvedValue([]);
    mocks.workspaces.selectWorkspace.mockReturnValue(true);
    mocks.createWorkspace.mockResolvedValue({
      id: "workspace-new",
      name: "Equipe",
      role: "OWNER",
      created_at: "2026-12-05T00:00:00Z",
    });
  });

  it("creates a workspace, refreshes authorized choices, and selects it", async () => {
    render(<WorkspaceListPage />);
    fireEvent.change(screen.getByLabelText("Nome"), { target: { value: "  Equipe  " } });
    fireEvent.click(screen.getByRole("button", { name: "Criar workspace" }));

    await waitFor(() => expect(mocks.createWorkspace).toHaveBeenCalledWith("verified-token", "Equipe"));
    expect(mocks.workspaces.refreshWorkspaces).toHaveBeenCalledWith("workspace-new");
    expect(mocks.router.push).toHaveBeenCalledWith("/workspaces/workspace-new");
  });

  it("shows the empty state without inventing workspace data", () => {
    render(<WorkspaceListPage />);

    expect(screen.getByText(/Você ainda não participa de um workspace/)).toBeInTheDocument();
  });
});
