import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  router: { replace: vi.fn() },
  auth: {
    status: "unauthenticated" as "loading" | "unauthenticated" | "authenticated" | "error",
    error: null as string | null,
    isConfigured: true,
    signIn: vi.fn<() => Promise<void>>(),
    signUp: vi.fn<() => Promise<{ confirmationRequired: boolean }>>(),
    signOut: vi.fn<() => Promise<void>>(),
    retrySession: vi.fn<() => Promise<void>>(),
    session: null,
    profile: null,
  },
}));

vi.mock("next/navigation", () => ({ useRouter: () => mocks.router }));
vi.mock("@/features/auth/auth-provider", () => ({ useAuth: () => mocks.auth }));

import { LoginForm } from "./login-form";

function fillCredentials() {
  fireEvent.change(screen.getByLabelText("E-mail"), { target: { value: "  pessoa@example.com  " } });
  fireEvent.change(screen.getByLabelText("Senha"), { target: { value: "senha-segura" } });
}

describe("LoginForm", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.auth.status = "unauthenticated";
    mocks.auth.error = null;
    mocks.auth.isConfigured = true;
    mocks.auth.signIn.mockResolvedValue(undefined);
    mocks.auth.signUp.mockResolvedValue({ confirmationRequired: false });
  });

  it("authenticates and navigates to the protected workspace route", async () => {
    render(<LoginForm mode="sign-in" />);
    fillCredentials();
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    await waitFor(() => expect(mocks.auth.signIn).toHaveBeenCalledWith("pessoa@example.com", "senha-segura"));
    expect(mocks.router.replace).toHaveBeenCalledWith("/workspaces");
  });

  it("shows the email confirmation message after signup without a session", async () => {
    mocks.auth.signUp.mockResolvedValue({ confirmationRequired: true });
    render(<LoginForm mode="sign-up" />);
    fillCredentials();
    fireEvent.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(await screen.findByText("Conta criada. Confira seu e-mail para confirmar o cadastro.")).toBeInTheDocument();
    expect(mocks.auth.signUp).toHaveBeenCalledWith(
      "pessoa@example.com",
      "senha-segura",
      expect.stringMatching(/\/login$/),
    );
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("reports authentication failures without displaying provider details", async () => {
    mocks.auth.signIn.mockRejectedValue(new Error("Não foi possível entrar. Confira o e-mail e a senha e tente novamente."));
    render(<LoginForm mode="sign-in" />);
    fillCredentials();
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível entrar.");
  });

  it("explains missing Supabase configuration and disables submission", () => {
    mocks.auth.isConfigured = false;
    render(<LoginForm mode="sign-in" />);

    expect(screen.getByRole("alert")).toHaveTextContent("Configure o Supabase");
    expect(screen.getByRole("button", { name: "Entrar" })).toBeDisabled();
  });
});
