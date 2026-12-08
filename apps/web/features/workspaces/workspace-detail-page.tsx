"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowLeft, UsersRound } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import { updateWorkspace, WorkspaceApiError } from "@/lib/api/workspaces";

export function WorkspaceDetailPage({ workspaceId }: { workspaceId: string }) {
  const { session } = useAuth();
  const { workspaces, isLoading, error: loadError, refreshWorkspaces } = useWorkspaces();
  const workspace = workspaces.find((item) => item.id === workspaceId);
  const [draftName, setDraftName] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const isOwner = workspace?.role === "OWNER";
  const currentName = draftName ?? workspace?.name ?? "";

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || !workspace) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const updated = await updateWorkspace(session.access_token, workspace.id, currentName.trim());
      setDraftName(updated.name);
      await refreshWorkspaces();
      setMessage("Workspace atualizado.");
    } catch (requestError) {
      setError(
        requestError instanceof WorkspaceApiError
          ? requestError.message
          : "Não foi possível atualizar o workspace. Tente novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  if (isLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando workspace…</p>;
  }
  if (loadError || !workspace) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>Workspace indisponível</AlertTitle>
          <AlertDescription>{loadError ?? "Workspace não encontrado ou sem acesso."}</AlertDescription>
        </Alert>
        {loadError && <Button type="button" variant="outline" onClick={() => void refreshWorkspaces()}>Tentar novamente</Button>}
        <Link href="/workspaces" className="block text-sm font-medium text-primary hover:underline">Voltar aos workspaces</Link>
      </div>
    );
  }

  return (
    <div className="space-y-7">
      <Link href="/workspaces" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft aria-hidden="true" size={16} />
        Todos os workspaces
      </Link>
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">{isOwner ? "Proprietário" : "Membro"}</p>
        <h1 className="text-3xl font-semibold tracking-tight">{workspace.name}</h1>
        <p className="text-sm leading-6 text-muted-foreground">Gerencie os dados básicos e o acesso da equipe.</p>
      </header>

      {(error || message) && (
        <Alert variant={error ? "destructive" : "default"}>
          <AlertTitle>{error ? "Não foi possível salvar" : "Pronto"}</AlertTitle>
          <AlertDescription>{error || message}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Dados do workspace</CardTitle>
          <CardDescription>
            {isOwner ? "O nome é visível para todos os membros." : "Somente OWNER pode alterar o nome."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isOwner ? (
            <form className="flex flex-col gap-4 sm:flex-row sm:items-end" onSubmit={handleSave} aria-busy={busy}>
              <Field className="flex-1">
                <FieldLabel htmlFor="workspace-name">Nome</FieldLabel>
                <Input
                  id="workspace-name"
                  value={currentName}
                  onChange={(event) => setDraftName(event.target.value)}
                  maxLength={150}
                  required
                  disabled={busy}
                />
              </Field>
              <Button type="submit" disabled={busy || !currentName.trim() || currentName.trim() === workspace.name}>
                {busy ? "Salvando…" : "Salvar alterações"}
              </Button>
            </form>
          ) : (
            <p className="rounded-md bg-muted px-3 py-2 text-sm">{workspace.name}</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <UsersRound aria-hidden="true" className="size-5 text-primary" />
            Pessoas e permissões
          </CardTitle>
          <CardDescription>Veja quem tem acesso e gerencie membros existentes.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild variant="outline">
            <Link href={`/workspaces/${workspace.id}/members`}>Gerenciar membros</Link>
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Projetos e histórias</CardTitle>
          <CardDescription>Organize projetos e acompanhe histórias de usuário versionadas.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild>
            <Link href={`/workspaces/${workspace.id}/projects`}>Abrir projetos</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
