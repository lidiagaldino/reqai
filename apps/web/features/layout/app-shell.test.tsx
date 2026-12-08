import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { replace: vi.fn(), push: vi.fn() },
  pathname: "/workspaces",
  auth: {
    profile: { id: "user-1", email: "pessoa@example.com", created_at: "2026-12-05T00:00:00Z" },
    signOut: vi.fn<() => Promise<void>>(),
  },
  workspaces: {
    workspaces: [
      { id: "workspace-1", name: "Produto", role: "OWNER", created_at: "2026-12-05T00:00:00Z" },
      { id: "workspace-2", name: "Pesquisa", role: "MEMBER", created_at: "2026-12-05T00:00:00Z" },
    ],
    selectedWorkspaceId: "workspace-1",
    isLoading: false,
    error: null,
    refreshWorkspaces: vi.fn(),
    selectWorkspace: vi.fn(() => true),
  },
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router, usePathname: () => mocks.pathname }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/features/workspaces/workspace-provider", () => ({ useWorkspaces: () => mocks.workspaces }));

import { AppShell } from "./app-shell";

describe("AppShell", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.auth.signOut.mockResolvedValue(undefined);
    mocks.pathname = "/workspaces";
    mocks.workspaces.selectWorkspace.mockReturnValue(true);
  });

  it("opens responsive navigation and selects an authorized workspace", () => {
    render(<AppShell><p>Página</p></AppShell>);

    const menu = screen.getByRole("button", { name: "Abrir navegação" });
    expect(menu).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(menu);

    expect(screen.getByRole("button", { name: "Fechar navegação" })).toHaveAttribute("aria-expanded", "true");
    const selector = screen.getByRole("combobox", { name: "Selecionar workspace" });
    expect(selector).toHaveValue("workspace-1");
    expect(screen.getByRole("link", { name: "Workspaces" })).toHaveAttribute("aria-current", "page");
    fireEvent.change(selector, { target: { value: "workspace-2" } });
    expect(mocks.workspaces.selectWorkspace).toHaveBeenCalledWith("workspace-2");
    expect(mocks.router.push).toHaveBeenCalledWith("/workspaces/workspace-2");
  });

  it("ends the Supabase session and navigates to login", async () => {
    render(<AppShell><p>Página</p></AppShell>);
    fireEvent.click(screen.getByRole("button", { name: "Sair da conta" }));

    await waitFor(() => expect(mocks.auth.signOut).toHaveBeenCalledOnce());
    expect(mocks.router.replace).toHaveBeenCalledWith("/login");
  });
});
