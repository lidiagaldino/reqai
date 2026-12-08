"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BriefcaseBusiness, Plus } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import { createWorkspace, WorkspaceApiError } from "@/lib/api/workspaces";

function apiMessage(error: unknown, fallback: string): string {
  return error instanceof WorkspaceApiError ? error.message : fallback;
}

export function WorkspaceListPage() {
  const router = useRouter();
  const { session } = useAuth();
  const {
    workspaces,
    isLoading,
    error: loadError,
    refreshWorkspaces,
    selectWorkspace,
  } = useWorkspaces();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session) return;
    setBusy(true);
    setError("");
    try {
      const workspace = await createWorkspace(session.access_token, name.trim());
      await refreshWorkspaces(workspace.id);
      router.push(`/workspaces/${workspace.id}`);
    } catch (requestError) {
      setError(apiMessage(requestError, "Não foi possível criar o workspace. Tente novamente."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">Área de trabalho compartilhada</p>
        <h1 className="text-3xl font-semibold tracking-tight">Workspaces</h1>
        <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
          Crie um espaço ou selecione um workspace ao qual sua conta já tenha acesso.
        </p>
      </header>

      {(error || loadError) && (
        <Alert variant="destructive">
          <AlertTitle>Não foi possível concluir</AlertTitle>
          <AlertDescription>{error || loadError}</AlertDescription>
        </Alert>
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(280px,0.75fr)]">
        <section aria-labelledby="workspaces-heading" className="space-y-4">
          <h2 id="workspaces-heading" className="text-lg font-semibold">Seus workspaces</h2>
          {isLoading ? (
            <p role="status" className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
              Carregando workspaces…
            </p>
          ) : workspaces.length ? (
            <ul className="grid gap-3">
              {workspaces.map((workspace) => (
                <li key={workspace.id}>
                  <Link
                    href={`/workspaces/${workspace.id}`}
                    onClick={() => selectWorkspace(workspace.id)}
                    className="group flex items-center gap-4 rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/40 hover:bg-indigo-50/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-primary">
                      <BriefcaseBusiness aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-medium">{workspace.name}</span>
                      <span className="mt-1 block text-xs text-muted-foreground">
                        Papel: {workspace.role === "OWNER" ? "Proprietário" : "Membro"}
                      </span>
                    </span>
                    <ArrowRight aria-hidden="true" className="size-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <Card className="border-dashed shadow-none">
              <CardContent className="p-6 text-sm text-muted-foreground">
                Você ainda não participa de um workspace. Crie um novo ou peça a um proprietário para adicionar sua conta.
              </CardContent>
            </Card>
          )}
          {loadError && (
            <Button type="button" variant="outline" onClick={() => void refreshWorkspaces()}>
              Tentar novamente
            </Button>
          )}
        </section>

        <Card className="h-fit">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Plus aria-hidden="true" className="size-5 text-primary" />
              Criar workspace
            </CardTitle>
            <CardDescription>Você será o proprietário deste espaço.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={handleCreate} aria-busy={busy}>
              <Field>
                <FieldLabel htmlFor="workspace-name">Nome</FieldLabel>
                <Input
                  id="workspace-name"
                  name="name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={150}
                  required
                  disabled={busy}
                  placeholder="Ex.: Projeto ReqAI"
                />
                <FieldDescription>Use até 150 caracteres.</FieldDescription>
              </Field>
              <Button type="submit" className="w-full" disabled={busy || !name.trim()}>
                {busy ? "Criando…" : "Criar workspace"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
