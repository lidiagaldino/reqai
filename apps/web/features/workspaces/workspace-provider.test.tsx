import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  auth: {
    profile: { id: "user-1", email: "owner@example.com", created_at: "2026-12-05T00:00:00Z" },
    session: { access_token: "verified-token" },
    status: "authenticated",
    signOut: vi.fn<() => Promise<void>>(),
  },
  fetchWorkspaces: vi.fn(),
}));

vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));
vi.mock("@/lib/api/workspaces", () => ({
  fetchWorkspaces: mocks.fetchWorkspaces,
  WorkspaceApiError: class WorkspaceApiError extends Error {
    constructor(readonly status: number, readonly code: string, message: string) { super(message); }
  },
}));

import { useWorkspaces, WorkspaceProvider } from "./workspace-provider";

const items = [
  { id: "w-1", name: "Produto", role: "OWNER" as const, created_at: "2026-12-05T00:00:00Z" },
  { id: "w-2", name: "Pesquisa", role: "MEMBER" as const, created_at: "2026-12-05T00:00:01Z" },
];

function WorkspaceProbe() {
  const { selectedWorkspace, selectWorkspace, workspaces } = useWorkspaces();
  return (
    <div>
      <p>{selectedWorkspace?.name ?? "sem seleção"}</p>
      <p>{workspaces.length}</p>
      <button onClick={() => selectWorkspace("w-2")}>Selecionar pesquisa</button>
    </div>
  );
}

describe("WorkspaceProvider", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    const store = new Map<string, string>();
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      value: {
        clear: () => store.clear(),
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => store.set(key, value),
        removeItem: (key: string) => store.delete(key),
      },
    });
    mocks.auth.status = "authenticated";
    mocks.auth.signOut.mockResolvedValue(undefined);
    mocks.fetchWorkspaces.mockResolvedValue(items);
  });

  it("loads only API-authorized workspace options and restores the user selection", async () => {
    window.localStorage.setItem("reqai:selected-workspace:user-1", "w-2");
    render(<WorkspaceProvider><WorkspaceProbe /></WorkspaceProvider>);

    expect(await screen.findByText("Pesquisa")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(mocks.fetchWorkspaces).toHaveBeenCalledWith("verified-token");
  });

  it("persists a new selection under the authenticated user", async () => {
    render(<WorkspaceProvider><WorkspaceProbe /></WorkspaceProvider>);
    await waitFor(() => expect(screen.getByText("Produto")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "Selecionar pesquisa" }));

    expect(await screen.findByText("Pesquisa")).toBeInTheDocument();
    expect(window.localStorage.getItem("reqai:selected-workspace:user-1")).toBe("w-2");
  });
});
