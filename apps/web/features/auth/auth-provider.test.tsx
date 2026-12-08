import { useState } from "react";
import type { Session } from "@supabase/supabase-js";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProfileRequestError } from "@/lib/api/profile";

const mocks = vi.hoisted(() => ({
  supabase: {
    auth: {
      onAuthStateChange: vi.fn(),
      getSession: vi.fn(),
      signInWithPassword: vi.fn(),
      signUp: vi.fn(),
      signOut: vi.fn(),
    },
  },
  fetchProfile: vi.fn(),
}));

vi.mock("@/lib/supabase/browser", () => ({
  createSupabaseBrowserClient: () => mocks.supabase,
  isSupabaseConfigured: true,
}));
vi.mock("@/lib/api/profile", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/profile")>();
  return { ...actual, fetchProfile: mocks.fetchProfile };
});

import { AuthProvider, useAuth } from "./auth-provider";

const session = {
  access_token: "test-access-token",
  user: { id: "user-1", email: "pessoa@example.com" },
} as Session;

function AuthProbe() {
  const auth = useAuth();
  const [supabaseLoginComplete, setSupabaseLoginComplete] = useState(false);
  return (
    <div>
      <p role="status">{auth.status}</p>
      {auth.error && <p role="alert">{auth.error}</p>}
      {auth.profile && <p>{auth.profile.email}</p>}
      {supabaseLoginComplete && <p>Login Supabase concluído</p>}
      <button
        onClick={() =>
          void auth.signIn("pessoa@example.com", "senha-segura").then(() =>
            setSupabaseLoginComplete(true),
          )
        }
      >
        Entrar
      </button>
      <button onClick={() => void auth.signOut()}>Sair</button>
      <button onClick={() => void auth.signUp("pessoa@example.com", "senha-segura", "https://app.example/login")}>
        Criar conta
      </button>
    </div>
  );
}

function renderProvider() {
  return render(<AuthProvider><AuthProbe /></AuthProvider>);
}

describe("AuthProvider", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.supabase.auth.onAuthStateChange.mockReturnValue({
      data: { subscription: { unsubscribe: vi.fn() } },
    });
    mocks.supabase.auth.getSession.mockResolvedValue({ data: { session: null }, error: null });
    mocks.supabase.auth.signInWithPassword.mockResolvedValue({ data: { session }, error: null });
    mocks.supabase.auth.signUp.mockResolvedValue({ data: { session: null }, error: null });
    mocks.supabase.auth.signOut.mockResolvedValue({ error: null });
    mocks.fetchProfile.mockResolvedValue({
      id: "user-1",
      email: "pessoa@example.com",
      created_at: "2026-12-05T00:00:00Z",
    });
  });

  it("validates the Supabase token with the API before marking the session authenticated", async () => {
    renderProvider();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("pessoa@example.com")).toBeInTheDocument();
    expect(mocks.supabase.auth.signInWithPassword).toHaveBeenCalledWith({
      email: "pessoa@example.com",
      password: "senha-segura",
    });
    expect(mocks.fetchProfile).toHaveBeenCalledWith("test-access-token");
    expect(screen.getByRole("status")).toHaveTextContent("authenticated");
  });

  it("returns after Supabase login while the API validation is still pending", async () => {
    let resolveProfile: ((profile: { id: string; email: string; created_at: string }) => void) | undefined;
    mocks.fetchProfile.mockReturnValue(
      new Promise((resolve) => {
        resolveProfile = resolve;
      }),
    );
    renderProvider();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Login Supabase concluído")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("loading");
    expect(mocks.fetchProfile).toHaveBeenCalledWith("test-access-token");

    resolveProfile?.({
      id: "user-1",
      email: "pessoa@example.com",
      created_at: "2026-12-05T00:00:00Z",
    });
    expect(await screen.findByText("pessoa@example.com")).toBeInTheDocument();
  });

  it("clears profile and session state on logout", async () => {
    renderProvider();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByText("pessoa@example.com")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Sair" }));
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));
    expect(screen.queryByText("pessoa@example.com")).not.toBeInTheDocument();
    expect(mocks.supabase.auth.signOut).toHaveBeenCalledWith({ scope: "local" });
  });

  it("does not authenticate when the API rejects the JWT", async () => {
    mocks.fetchProfile.mockRejectedValue(new ProfileRequestError(401));
    renderProvider();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    await waitFor(() => expect(mocks.supabase.auth.signOut).toHaveBeenCalledWith({ scope: "local" }));
    expect(screen.queryByText("pessoa@example.com")).not.toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent("Sua sessão expirou.");
  });

  it("requires email confirmation when Supabase returns no signup session", async () => {
    renderProvider();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("unauthenticated"));
    fireEvent.click(screen.getByRole("button", { name: "Criar conta" }));

    await waitFor(() => expect(mocks.supabase.auth.signUp).toHaveBeenCalledWith({
      email: "pessoa@example.com",
      password: "senha-segura",
      options: { emailRedirectTo: "https://app.example/login" },
    }));
    expect(screen.getByRole("status")).toHaveTextContent("unauthenticated");
  });
});
