"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowLeft, CircleUserRound, UserPlus } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import {
  addWorkspaceMember,
  fetchWorkspaceMembers,
  removeWorkspaceMember,
  WorkspaceApiError,
  type WorkspaceMember,
} from "@/lib/api/workspaces";

export function WorkspaceMembersPage({ workspaceId }: { workspaceId: string }) {
  const { session } = useAuth();
  const { workspaces, isLoading: workspacesLoading } = useWorkspaces();
  const workspace = workspaces.find((item) => item.id === workspaceId);
  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [membersLoading, setMembersLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [removingUserId, setRemovingUserId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const isOwner = workspace?.role === "OWNER";
  const ownerCount = members.filter((member) => member.role === "OWNER").length;
  const accessToken = session?.access_token;
  const authorizedWorkspaceId = workspace?.id;

  useEffect(() => {
    if (!authorizedWorkspaceId || !accessToken) return;
    let active = true;
    void fetchWorkspaceMembers(accessToken, authorizedWorkspaceId)
      .then((results) => {
        if (!active) return;
        setMembers(results);
        setError("");
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setError(
          requestError instanceof WorkspaceApiError
            ? requestError.message
            : "Não foi possível carregar os membros. Verifique a conexão e tente novamente.",
        );
        setMembers([]);
      })
      .finally(() => {
        if (active) setMembersLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, authorizedWorkspaceId, reloadKey]);

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || !workspace) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await addWorkspaceMember(session.access_token, workspace.id, email.trim());
      setEmail("");
      setMessage("Membro adicionado ao workspace.");
      setMembersLoading(true);
      setReloadKey((value) => value + 1);
    } catch (requestError) {
      setError(
        requestError instanceof WorkspaceApiError
          ? requestError.message
          : "Não foi possível adicionar o membro. Tente novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove(member: WorkspaceMember) {
    if (!session || !workspace) return;
    setRemovingUserId(member.user_id);
    setError("");
    setMessage("");
    try {
      await removeWorkspaceMember(session.access_token, workspace.id, member.user_id);
      setMessage("Acesso do membro removido.");
      setMembersLoading(true);
      setReloadKey((value) => value + 1);
    } catch (requestError) {
      setError(
        requestError instanceof WorkspaceApiError
          ? requestError.message
          : "Não foi possível remover o membro. Tente novamente.",
      );
    } finally {
      setRemovingUserId(null);
    }
  }

  if (workspacesLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando workspace…</p>;
  }
  if (!workspace) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>Workspace indisponível</AlertTitle>
          <AlertDescription>Workspace não encontrado ou sem acesso.</AlertDescription>
        </Alert>
        <Link href="/workspaces" className="text-sm font-medium text-primary hover:underline">Voltar aos workspaces</Link>
      </div>
    );
  }

  return (
    <div className="space-y-7">
      <Link href={`/workspaces/${workspace.id}`} className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft aria-hidden="true" size={16} />
        {workspace.name}
      </Link>
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">Workspace compartilhado</p>
        <h1 className="text-3xl font-semibold tracking-tight">Membros</h1>
        <p className="text-sm leading-6 text-muted-foreground">{workspace.name}</p>
      </header>

      {(error || message) && (
        <Alert variant={error ? "destructive" : "default"}>
          <AlertTitle>{error ? "Não foi possível concluir" : "Pronto"}</AlertTitle>
          <AlertDescription>{error || message}</AlertDescription>
        </Alert>
      )}

      {isOwner && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <UserPlus aria-hidden="true" className="size-5 text-primary" />
              Adicionar membro
            </CardTitle>
            <CardDescription>O usuário precisa já ter entrado no ReqAI. O novo papel será MEMBER.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="flex flex-col gap-4 sm:flex-row sm:items-end" onSubmit={handleAdd} aria-busy={busy}>
              <Field className="flex-1">
                <FieldLabel htmlFor="member-email">E-mail do usuário</FieldLabel>
                <Input
                  id="member-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  maxLength={320}
                  required
                  disabled={busy}
                  placeholder="pessoa@exemplo.com"
                />
                <FieldDescription>Não enviamos convite; o cadastro precisa existir.</FieldDescription>
              </Field>
              <Button type="submit" disabled={busy || !email.trim()}>
                {busy ? "Adicionando…" : "Adicionar"}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      <section aria-labelledby="members-list-heading" className="space-y-4">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 id="members-list-heading" className="text-lg font-semibold">Pessoas com acesso</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {isOwner ? "OWNER administra o workspace; MEMBER participa do trabalho." : "Você pode consultar os membros deste workspace."}
            </p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={() => { setMembersLoading(true); setReloadKey((value) => value + 1); }} disabled={membersLoading}>
            Atualizar
          </Button>
        </div>

        {membersLoading ? (
          <p role="status" className="rounded-xl border border-border bg-card p-5 text-sm text-muted-foreground">Carregando membros…</p>
        ) : members.length ? (
          <ul className="divide-y divide-border rounded-xl border border-border bg-card">
            {members.map((member) => {
              const protectedOwner = member.role === "OWNER" && ownerCount <= 1;
              return (
                <li key={member.user_id} className="flex flex-wrap items-center gap-3 p-4 sm:flex-nowrap sm:px-5">
                  <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground">
                    <CircleUserRound aria-hidden="true" size={19} />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium">{member.email}</span>
                    <span className="mt-1 block text-xs text-muted-foreground">
                      {member.role === "OWNER" ? "Proprietário (OWNER)" : "Membro (MEMBER)"}
                      {protectedOwner ? " · último proprietário protegido" : ""}
                    </span>
                  </span>
                  {isOwner && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={Boolean(removingUserId) || protectedOwner}
                      onClick={() => void handleRemove(member)}
                    >
                      {removingUserId === member.user_id ? "Removendo…" : "Remover acesso"}
                    </Button>
                  )}
                </li>
              );
            })}
          </ul>
        ) : (
          <Card className="border-dashed shadow-none">
            <CardContent className="p-5 text-sm text-muted-foreground">Nenhum membro foi encontrado.</CardContent>
          </Card>
        )}
        {error && members.length === 0 && !membersLoading && (
          <Button type="button" variant="outline" onClick={() => { setMembersLoading(true); setReloadKey((value) => value + 1); }}>
            Tentar novamente
          </Button>
        )}
      </section>
    </div>
  );
}
