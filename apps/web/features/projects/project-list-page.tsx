"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BriefcaseBusiness, Plus } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import { ApiRequestError } from "@/lib/api/request";
import { createProject, fetchProjectPage, type ProjectSummary } from "@/lib/api/projects";

export function ProjectListPage({ workspaceId }: { workspaceId: string }) {
  const router = useRouter();
  const { session } = useAuth();
  const { workspaces, isLoading: workspacesLoading } = useWorkspaces();
  const workspace = workspaces.find((item) => item.id === workspaceId);
  const accessToken = session?.access_token;
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [name, setName] = useState("");
  const [context, setContext] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadProjects = useCallback(async (pageCursor?: string, append = false) => {
    if (!accessToken || !workspace) return;
    if (append) setLoadingMore(true);
    else setLoading(true);
    setError("");
    try {
      const page = await fetchProjectPage(accessToken, workspace.id, 20, pageCursor);
      setProjects((current) => append ? [...current, ...page.items] : page.items);
      setNextCursor(page.next_cursor);
    } catch (requestError) {
      setError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível carregar os projetos. Tente novamente.",
      );
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, [accessToken, workspace]);

  useEffect(() => {
    if (!accessToken || !workspace) return;
    let active = true;
    void fetchProjectPage(accessToken, workspace.id, 20)
      .then((page) => {
        if (!active) return;
        setProjects(page.items);
        setNextCursor(page.next_cursor);
        setError("");
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setError(
          requestError instanceof ApiRequestError
            ? requestError.message
            : "Não foi possível carregar os projetos. Tente novamente.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, reloadKey, workspace]);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken || !workspace) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const project = await createProject(accessToken, workspace.id, {
        name: name.trim(),
        context: context.trim(),
      });
      setName("");
      setContext("");
      setMessage("Projeto criado.");
      router.push(`/workspaces/${workspace.id}/projects/${project.id}`);
    } catch (requestError) {
      setError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível criar o projeto. Tente novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  if (workspacesLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando workspace…</p>;
  }
  if (!workspace) {
    return (
      <Alert variant="destructive">
        <AlertTitle>Workspace indisponível</AlertTitle>
        <AlertDescription>Workspace não encontrado ou sem acesso.</AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-7">
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">{workspace.name}</p>
        <h1 className="text-3xl font-semibold tracking-tight">Projetos</h1>
        <p className="text-sm leading-6 text-muted-foreground">
          Cada projeto guarda o contexto de negócio usado pelas histórias.
        </p>
      </header>

      {(error || message) && (
        <Alert variant={error ? "destructive" : "default"}>
          <AlertTitle>{error ? "Não foi possível concluir" : "Pronto"}</AlertTitle>
          <AlertDescription>{error || message}</AlertDescription>
        </Alert>
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(300px,0.75fr)]">
        <section aria-labelledby="project-list-heading" className="space-y-4">
          <h2 id="project-list-heading" className="text-lg font-semibold">Seus projetos</h2>
          {loading ? (
            <p role="status" className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
              Carregando projetos…
            </p>
          ) : error ? (
            <Button type="button" variant="outline" onClick={() => {
              setError("");
              setLoading(true);
              setReloadKey((value) => value + 1);
            }}>
              Tentar novamente
            </Button>
          ) : projects.length ? (
            <ul className="grid gap-3">
              {projects.map((project) => (
                <li key={project.id}>
                  <Link
                    href={`/workspaces/${workspace.id}/projects/${project.id}`}
                    className="group flex items-center gap-4 rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/40 hover:bg-indigo-50/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-primary">
                      <BriefcaseBusiness aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-medium">{project.name}</span>
                      <span className="mt-1 block text-xs text-muted-foreground">
                        Revisão {project.revision}
                      </span>
                    </span>
                    <ArrowRight aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <Card className="border-dashed shadow-none">
              <CardContent className="p-6 text-sm text-muted-foreground">
                Nenhum projeto neste workspace. Crie o primeiro para cadastrar histórias.
              </CardContent>
            </Card>
          )}
          {nextCursor && !loading && !error && (
            <Button
              type="button"
              variant="outline"
              disabled={loadingMore}
              onClick={() => {
                void loadProjects(nextCursor, true);
              }}
            >
              {loadingMore ? "Carregando…" : "Carregar mais projetos"}
            </Button>
          )}
        </section>

        <Card className="h-fit">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Plus aria-hidden="true" className="size-5 text-primary" />
              Novo projeto
            </CardTitle>
            <CardDescription>O contexto poderá ser revisado sem alterar snapshots existentes.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={handleCreate} aria-busy={busy}>
              <Field>
                <FieldLabel htmlFor="project-name">Nome</FieldLabel>
                <Input
                  id="project-name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={150}
                  required
                  disabled={busy}
                  placeholder="Ex.: Checkout"
                />
                <FieldDescription>Use até 150 caracteres.</FieldDescription>
              </Field>
              <Field>
                <FieldLabel htmlFor="project-context">Contexto de negócio</FieldLabel>
                <textarea
                  id="project-context"
                  value={context}
                  onChange={(event) => setContext(event.target.value)}
                  maxLength={20_000}
                  rows={5}
                  disabled={busy}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
                  placeholder="Público, regras e limites do produto…"
                />
              </Field>
              <Button type="submit" className="w-full" disabled={busy || !name.trim()}>
                {busy ? "Criando…" : "Criar projeto"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
