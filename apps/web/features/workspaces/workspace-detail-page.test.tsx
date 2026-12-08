import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  auth: { session: { access_token: "verified-token" } },
  workspaces: {
    workspaces: [
      {
        id: "workspace-1",
        name: "Produto",
        role: "OWNER" as "OWNER" | "MEMBER",
        created_at: "2026-12-05T00:00:00Z",
      },
    ],
    isLoading: false,
    error: null as string | null,
    refreshWorkspaces: vi.fn<() => Promise<unknown[]>>(),
  },
  updateWorkspace: vi.fn(),
}));

vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/workspaces", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/workspaces")>();
  return { ...actual, updateWorkspace: mocks.updateWorkspace };
});

import { WorkspaceDetailPage } from "./workspace-detail-page";

describe("WorkspaceDetailPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.workspaces.workspaces[0].role = "OWNER";
    mocks.workspaces.isLoading = false;
    mocks.workspaces.error = null;
    mocks.workspaces.refreshWorkspaces.mockResolvedValue(mocks.workspaces.workspaces);
    mocks.updateWorkspace.mockResolvedValue({
      id: "workspace-1",
      name: "Novo nome",
      role: "OWNER",
      created_at: "2026-12-05T00:00:00Z",
    });
  });

  it("lets OWNER edit workspace details", async () => {
    render(<WorkspaceDetailPage workspaceId="workspace-1" />);
    const input = screen.getByLabelText("Nome");
    fireEvent.change(input, { target: { value: "Novo nome" } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar alterações" }));

    await waitFor(() => expect(mocks.updateWorkspace).toHaveBeenCalledWith(
      "verified-token",
      "workspace-1",
      "Novo nome",
    ));
    expect(await screen.findByText("Workspace atualizado.")).toBeInTheDocument();
  });

  it("shows workspace details without edit controls for MEMBER", () => {
    mocks.workspaces.workspaces[0].role = "MEMBER";
    render(<WorkspaceDetailPage workspaceId="workspace-1" />);

    expect(screen.getByText("Somente OWNER pode alterar o nome.")).toBeInTheDocument();
    expect(screen.queryByLabelText("Nome")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Salvar alterações" })).not.toBeInTheDocument();
  });
});
