"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ChevronDown, CircleUserRound, FolderKanban, LogOut, Menu, Sparkles, X } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";

export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { profile, signOut } = useAuth();
  const {
    workspaces,
    selectedWorkspaceId,
    isLoading: workspacesLoading,
    error: workspaceError,
    selectWorkspace,
  } = useWorkspaces();
  const [menuOpen, setMenuOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSignOut() {
    setBusy(true);
    setError("");
    try {
      await signOut();
      router.replace("/login");
    } catch (signOutError) {
      setError(signOutError instanceof Error ? signOutError.message : "Não foi possível sair.");
    } finally {
      setBusy(false);
    }
  }

  function handleWorkspaceChange(workspaceId: string) {
    if (selectWorkspace(workspaceId)) router.push(`/workspaces/${workspaceId}`);
  }

  return (
    <div className="min-h-screen bg-background md:flex">
      <header className="flex h-16 items-center justify-between border-b border-border bg-card px-4 md:hidden">
        <Link href="/workspaces" className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="flex size-9 items-center justify-center rounded-xl bg-indigo-50 text-primary">
            <Sparkles aria-hidden="true" size={19} />
          </span>
          ReqAI
        </Link>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={menuOpen ? "Fechar navegação" : "Abrir navegação"}
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
        </Button>
      </header>

      <aside
        className={`${menuOpen ? "flex" : "hidden"} w-full flex-col border-b border-border bg-card px-4 py-5 md:flex md:min-h-screen md:w-64 md:shrink-0 md:border-b-0 md:border-r md:px-5`}
      >
        <Link href="/workspaces" className="hidden items-center gap-3 px-2 text-sm font-semibold tracking-wide md:flex">
          <span className="flex size-10 items-center justify-center rounded-xl bg-indigo-50 text-primary">
            <Sparkles aria-hidden="true" />
          </span>
          ReqAI
        </Link>

        <div className="mt-2 md:mt-9">
          <p className="mb-2 px-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
            Workspace
          </p>
          <label className="sr-only" htmlFor="workspace-selector">Selecionar workspace</label>
          <div className="relative">
            <select
              id="workspace-selector"
              aria-label="Selecionar workspace"
              className="h-auto min-h-11 w-full appearance-none rounded-md border border-border bg-background py-2 pl-3 pr-10 text-left text-sm outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40 disabled:opacity-70"
              value={selectedWorkspaceId ?? ""}
              disabled={workspacesLoading || workspaces.length === 0}
              onChange={(event) => handleWorkspaceChange(event.target.value)}
            >
              <option value="">
                {workspacesLoading
                  ? "Carregando workspaces…"
                  : workspaceError
                    ? "Workspaces indisponíveis"
                    : workspaces.length === 0
                      ? "Nenhum workspace"
                      : "Selecione um workspace"}
              </option>
              {workspaces.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
            <ChevronDown aria-hidden="true" className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          </div>
        </div>

        <nav id="primary-navigation" aria-label="Navegação principal" className="mt-6 flex flex-col gap-1">
          <Link
            href="/workspaces"
            aria-current={pathname === "/workspaces" ? "page" : undefined}
            onClick={() => setMenuOpen(false)}
            className={`flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium ${pathname === "/workspaces" ? "bg-indigo-50 text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}
          >
            <FolderKanban aria-hidden="true" size={18} />
            Workspaces
          </Link>
          {selectedWorkspaceId && (
            <>
              <Link
                href={`/workspaces/${selectedWorkspaceId}`}
                aria-current={pathname === `/workspaces/${selectedWorkspaceId}` ? "page" : undefined}
                onClick={() => setMenuOpen(false)}
                className={`flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium ${pathname === `/workspaces/${selectedWorkspaceId}` ? "bg-indigo-50 text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}
              >
                <FolderKanban aria-hidden="true" size={18} />
                Workspace atual
              </Link>
              <Link
                href={`/workspaces/${selectedWorkspaceId}/members`}
                aria-current={pathname === `/workspaces/${selectedWorkspaceId}/members` ? "page" : undefined}
                onClick={() => setMenuOpen(false)}
                className={`flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium ${pathname === `/workspaces/${selectedWorkspaceId}/members` ? "bg-indigo-50 text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}
              >
                <CircleUserRound aria-hidden="true" size={18} />
                Membros
              </Link>
              <Link
                href={`/workspaces/${selectedWorkspaceId}/projects`}
                aria-current={pathname.startsWith(`/workspaces/${selectedWorkspaceId}/projects`) ? "page" : undefined}
                onClick={() => setMenuOpen(false)}
                className={`flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium ${pathname.startsWith(`/workspaces/${selectedWorkspaceId}/projects`) ? "bg-indigo-50 text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}
              >
                <FolderKanban aria-hidden="true" size={18} />
                Projetos
              </Link>
            </>
          )}
        </nav>

        <div className="mt-auto border-t border-border pt-4">
          <div className="flex items-center gap-3 px-2 py-2">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground">
              <CircleUserRound aria-hidden="true" size={19} />
            </span>
            <span className="min-w-0 flex-1 truncate text-sm" title={profile?.email}>
              {profile?.email}
            </span>
          </div>
          <Button
            type="button"
            variant="ghost"
            className="mt-2 w-full justify-start text-muted-foreground"
            disabled={busy}
            onClick={() => void handleSignOut()}
          >
            <LogOut aria-hidden="true" />
            {busy ? "Encerrando sessão…" : "Sair da conta"}
          </Button>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="hidden h-16 items-center justify-end border-b border-border bg-card px-8 md:flex">
          <span className="text-sm text-muted-foreground">{profile?.email}</span>
        </header>
        {error && (
          <div className="px-4 pt-4 md:px-8">
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          </div>
        )}
        <main className="mx-auto w-full max-w-6xl p-5 sm:p-8 lg:p-10">{children}</main>
      </div>
    </div>
  );
}
