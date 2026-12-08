import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { replace: vi.fn() },
  auth: {
    status: "loading" as "loading" | "unauthenticated" | "authenticated" | "error",
    error: null as string | null,
    retrySession: vi.fn<() => Promise<void>>(),
  },
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));

import { AuthGuard } from "./auth-guard";

describe("AuthGuard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.auth.status = "loading";
    mocks.auth.error = null;
    mocks.auth.retrySession.mockResolvedValue(undefined);
  });

  it("does not render private content while the session is unresolved", () => {
    render(<AuthGuard><p>Conteúdo privado</p></AuthGuard>);

    expect(screen.getByRole("status")).toHaveTextContent("Validando sua sessão");
    expect(screen.queryByText("Conteúdo privado")).not.toBeInTheDocument();
  });

  it("redirects visitors without a session to login", async () => {
    mocks.auth.status = "unauthenticated";
    render(<AuthGuard><p>Conteúdo privado</p></AuthGuard>);

    await waitFor(() => expect(mocks.router.replace).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("Conteúdo privado")).not.toBeInTheDocument();
  });

  it("renders protected content only after API identity verification", () => {
    mocks.auth.status = "authenticated";
    render(<AuthGuard><p>Conteúdo privado</p></AuthGuard>);

    expect(screen.getByText("Conteúdo privado")).toBeInTheDocument();
  });

  it("offers retry when identity validation fails", async () => {
    mocks.auth.status = "error";
    mocks.auth.error = "A API está indisponível.";
    render(<AuthGuard><p>Conteúdo privado</p></AuthGuard>);

    expect(screen.getByRole("alert")).toHaveTextContent("A API está indisponível.");
    fireEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    await waitFor(() => expect(mocks.auth.retrySession).toHaveBeenCalledOnce());
    expect(screen.queryByText("Conteúdo privado")).not.toBeInTheDocument();
  });
});
