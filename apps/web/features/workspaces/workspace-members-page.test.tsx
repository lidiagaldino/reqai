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
  },
  fetchWorkspaceMembers: vi.fn(),
  addWorkspaceMember: vi.fn(),
  removeWorkspaceMember: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));
vi.mock("@/lib/api/workspaces", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/workspaces")>();
  return {
    ...actual,
    fetchWorkspaceMembers: mocks.fetchWorkspaceMembers,
    addWorkspaceMember: mocks.addWorkspaceMember,
    removeWorkspaceMember: mocks.removeWorkspaceMember,
  };
});

import { WorkspaceMembersPage } from "./workspace-members-page";

const owner = {
  user_id: "owner-1",
  email: "owner@example.com",
  role: "OWNER" as const,
  created_at: "2026-12-05T00:00:00Z",
};
const member = {
  user_id: "member-1",
  email: "member@example.com",
  role: "MEMBER" as const,
  created_at: "2026-12-05T00:00:01Z",
};

describe("WorkspaceMembersPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.workspaces.workspaces[0].role = "OWNER";
    mocks.workspaces.isLoading = false;
    mocks.fetchWorkspaceMembers.mockResolvedValue([owner, member]);
    mocks.addWorkspaceMember.mockResolvedValue({
      user_id: "member-2",
      email: "new@example.com",
      role: "MEMBER",
      created_at: "2026-12-05T00:00:02Z",
    });
    mocks.removeWorkspaceMember.mockResolvedValue(undefined);
  });

  it("allows OWNER to add an existing user by email", async () => {
    render(<WorkspaceMembersPage workspaceId="workspace-1" />);
    await screen.findByText("member@example.com");
    fireEvent.change(screen.getByLabelText("E-mail do usuário"), {
      target: { value: "new@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Adicionar" }));

    await waitFor(() => expect(mocks.addWorkspaceMember).toHaveBeenCalledWith(
      "verified-token",
      "workspace-1",
      "new@example.com",
    ));
    expect(await screen.findByText("Membro adicionado ao workspace.")).toBeInTheDocument();
  });

  it("keeps the last OWNER protected while allowing MEMBER removal", async () => {
    render(<WorkspaceMembersPage workspaceId="workspace-1" />);
    await screen.findByText("member@example.com");

    const removeButtons = screen.getAllByRole("button", { name: "Remover acesso" });
    expect(removeButtons[0]).toBeDisabled();
    expect(removeButtons[1]).toBeEnabled();
    fireEvent.click(removeButtons[1]);

    await waitFor(() => expect(mocks.removeWorkspaceMember).toHaveBeenCalledWith(
      "verified-token",
      "workspace-1",
      "member-1",
    ));
  });

  it("does not show administration controls to MEMBER", async () => {
    mocks.workspaces.workspaces[0].role = "MEMBER";
    render(<WorkspaceMembersPage workspaceId="workspace-1" />);
    await screen.findByText("member@example.com");

    expect(screen.queryByLabelText("E-mail do usuário")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Remover acesso" })).not.toBeInTheDocument();
  });
});
