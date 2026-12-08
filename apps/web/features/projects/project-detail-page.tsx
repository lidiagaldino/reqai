"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Plus, Search, Trash2 } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import { ApiRequestError } from "@/lib/api/request";
import { deleteProject, fetchProject, updateProject, type Project } from "@/lib/api/projects";
import {
  createRequirement,
  fetchRequirementPage,
  type RequirementState,
  type RequirementSummary,
} from "@/lib/api/requirements";

export function ProjectDetailPage({
  workspaceId,
  projectId,
}: {
  workspaceId: string;
  projectId: string;
}) {
  const router = useRouter();
  const { session } = useAuth();
  const { workspaces, isLoading: workspacesLoading } = useWorkspaces();
  const workspace = workspaces.find((item) => item.id === workspaceId);
  const accessToken = session?.access_token;
  const [project, setProject] = useState<Project | null>(null);
  const [projectLoading, setProjectLoading] = useState(true);
  const [projectError, setProjectError] = useState("");
  const [draftName, setDraftName] = useState<string | null>(null);
  const [draftContext, setDraftContext] = useState<string | null>(null);
  const [savingProject, setSavingProject] = useState(false);
  const [projectMessage, setProjectMessage] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deletingProject, setDeletingProject] = useState(false);
  const [requirements, setRequirements] = useState<RequirementSummary[]>([]);
  const [requirementsLoading, setRequirementsLoading] = useState(true);
  const [requirementsError, setRequirementsError] = useState("");
  const [reloadRequirements, setReloadRequirements] = useState(0);
  const [searchDraft, setSearchDraft] = useState("");
  const [search, setSearch] = useState("");
  const [stateFilter, setStateFilter] = useState<RequirementState | "ALL">("ALL");
  const [cursors, setCursors] = useState<(string | undefined)[]>([undefined]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [story, setStory] = useState("");
  const [creatingRequirement, setCreatingRequirement] = useState(false);
  const [createError, setCreateError] = useState("");
  const [createMessage, setCreateMessage] = useState("");
  const currentCursor = cursors[cursors.length - 1];

  useEffect(() => {
    if (!accessToken || !workspace) return;
    let active = true;
    void fetchProject(accessToken, projectId)
      .then((result) => {
        if (!active) return;
        if (result.workspace_id !== workspaceId) {
          setProject(null);
          setProjectError("Projeto não encontrado neste workspace.");
          return;
        }
        setProject(result);
        setProjectError("");
        setDraftName(result.name);
        setDraftContext(result.context);
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setProject(null);
        setProjectError(
          requestError instanceof ApiRequestError
            ? requestError.message
            : "Não foi possível carregar o projeto. Tente novamente.",
        );
      })
      .finally(() => {
        if (active) setProjectLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, projectId, workspace, workspaceId]);

  useEffect(() => {
    if (!accessToken || !workspace) return;
    let active = true;
    void fetchRequirementPage(accessToken, projectId, {
      q: search,
      state: stateFilter === "ALL" ? undefined : stateFilter,
      limit: 20,
      cursor: currentCursor,
    })
      .then((page) => {
        if (!active) return;
        setRequirements(page.items);
        setNextCursor(page.next_cursor);
        setRequirementsError("");
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setRequirements([]);
        setNextCursor(null);
        setRequirementsError(
          requestError instanceof ApiRequestError
            ? requestError.message
            : "Não foi possível carregar as histórias. Tente novamente.",
        );
      })
      .finally(() => {
        if (active) setRequirementsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, currentCursor, projectId, reloadRequirements, search, stateFilter, workspace]);

  async function handleSaveProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken || !project || draftName === null || draftContext === null) return;
    setSavingProject(true);
    setProjectError("");
    setProjectMessage("");
    try {
      const updated = await updateProject(accessToken, project.id, {
        name: draftName.trim(),
        context: draftContext.trim(),
        revision: project.revision,
      });
      setProject(updated);
      setDraftName(updated.name);
      setDraftContext(updated.context);
      setProjectMessage("Projeto atualizado. Snapshots de versões anteriores foram preservados.");
      setRequirementsLoading(true);
      setReloadRequirements((value) => value + 1);
    } catch (requestError) {
      setProjectError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível atualizar o projeto. Tente novamente.",
      );
    } finally {
      setSavingProject(false);
    }
  }

  async function handleCreateRequirement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken || !project) return;
    setCreatingRequirement(true);
    setCreateError("");
    setCreateMessage("");
    try {
      const created = await createRequirement(accessToken, project.id, {
        title: title.trim(),
        story: story.trim(),
      });
      setTitle("");
      setStory("");
      setCreateMessage("História criada como rascunho, versão 1.");
      setSearch("");
      setSearchDraft("");
      setStateFilter("ALL");
      setCursors([undefined]);
      setRequirementsLoading(true);
      setReloadRequirements((value) => value + 1);
      router.push(
        `/workspaces/${workspaceId}/projects/${project.id}/requirements/${created.id}`,
      );
    } catch (requestError) {
      setCreateError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível criar a história. Tente novamente.",
      );
    } finally {
      setCreatingRequirement(false);
    }
  }

  async function handleDeleteProject() {
    if (!accessToken || !project) return;
    setDeletingProject(true);
    setProjectError("");
    try {
      await deleteProject(accessToken, project.id);
      router.push(`/workspaces/${workspaceId}/projects`);
    } catch (requestError) {
      setProjectError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível excluir o projeto. Tente novamente.",
      );
    } finally {
      setDeletingProject(false);
    }
  }

  if (workspacesLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando projeto…</p>;
  }
  if (!workspace) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>Projeto indisponível</AlertTitle>
          <AlertDescription>Workspace não encontrado ou sem acesso.</AlertDescription>
        </Alert>
        <Link href={`/workspaces/${workspaceId}/projects`} className="text-sm font-medium text-primary hover:underline">
          Voltar aos projetos
        </Link>
      </div>
    );
  }
  if (projectLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando projeto…</p>;
  }
  if (!project) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>Projeto indisponível</AlertTitle>
          <AlertDescription>{projectError || "Projeto não encontrado ou sem acesso."}</AlertDescription>
        </Alert>
        <Link href={`/workspaces/${workspaceId}/projects`} className="text-sm font-medium text-primary hover:underline">
          Voltar aos projetos
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-7">
      <Link href={`/workspaces/${workspaceId}/projects`} className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft aria-hidden="true" size={16} />
        Projetos de {workspace.name}
      </Link>
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">Projeto · revisão {project.revision}</p>
        <h1 className="text-3xl font-semibold tracking-tight">{project.name}</h1>
        <p className="text-sm leading-6 text-muted-foreground">Gerencie o contexto e as histórias versionadas.</p>
      </header>

      {(projectError || projectMessage) && (
        <Alert variant={projectError ? "destructive" : "default"}>
          <AlertTitle>{projectError ? "Não foi possível salvar" : "Pronto"}</AlertTitle>
          <AlertDescription>{projectError || projectMessage}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Dados do projeto</CardTitle>
          <CardDescription>Contexto novo será copiado quando uma história gerar outra versão.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={handleSaveProject} aria-busy={savingProject}>
            <Field>
              <FieldLabel htmlFor="project-name">Nome</FieldLabel>
              <Input
                id="project-name"
                value={draftName ?? ""}
                onChange={(event) => setDraftName(event.target.value)}
                maxLength={150}
                required
                disabled={savingProject}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="project-context">Contexto de negócio</FieldLabel>
              <textarea
                id="project-context"
                value={draftContext ?? ""}
                onChange={(event) => setDraftContext(event.target.value)}
                maxLength={20_000}
                rows={6}
                disabled={savingProject}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
              />
              <FieldDescription>Até 20.000 caracteres. Versões anteriores mantêm o snapshot original.</FieldDescription>
            </Field>
            <Button
              type="submit"
              disabled={savingProject || !draftName?.trim() || (
                draftName === project.name && draftContext === project.context
              )}
            >
              {savingProject ? "Salvando…" : "Salvar projeto"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {workspace.role === "OWNER" && (
      <Card className="border-destructive/40">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg text-destructive">
            <Trash2 aria-hidden="true" className="size-5" />
            Excluir projeto
          </CardTitle>
          <CardDescription>
            O projeto deixará de aparecer e não poderá ser editado. Histórias e versões serão preservadas.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {confirmDelete ? (
            <Alert variant="destructive">
              <AlertTitle>Confirmar exclusão de “{project.name}”?</AlertTitle>
              <AlertDescription>
                Esta ação oculta o projeto de todo o workspace. O histórico será mantido e não há restauração nesta tela.
              </AlertDescription>
            </Alert>
          ) : null}
          <div className="flex flex-wrap gap-2">
            {confirmDelete ? (
              <>
                <Button
                  type="button"
                  className="bg-destructive text-white hover:bg-destructive/90"
                  disabled={deletingProject}
                  onClick={() => void handleDeleteProject()}
                >
                  {deletingProject ? "Excluindo…" : "Confirmar exclusão"}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={deletingProject}
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancelar
                </Button>
              </>
            ) : (
              <Button
                type="button"
                variant="outline"
                className="border-destructive/50 text-destructive hover:bg-destructive/5"
                onClick={() => setConfirmDelete(true)}
              >
                Excluir projeto
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
      )}

      <section aria-labelledby="requirements-heading" className="space-y-4">
        <div className="space-y-1">
          <h2 id="requirements-heading" className="text-xl font-semibold">Histórias de usuário</h2>
          <p className="text-sm text-muted-foreground">Pesquise pelo título ou pelo texto da história e filtre pelo estado.</p>
        </div>
        <Card>
          <CardContent className="p-5">
            <form
              className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_220px_auto] sm:items-end"
              onSubmit={(event) => {
                event.preventDefault();
                setSearch(searchDraft.trim());
                setCursors([undefined]);
                setRequirementsLoading(true);
              }}
            >
              <Field>
                <FieldLabel htmlFor="requirement-search">Pesquisar histórias</FieldLabel>
                <Input
                  id="requirement-search"
                  value={searchDraft}
                  onChange={(event) => setSearchDraft(event.target.value)}
                  placeholder="Título ou texto"
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="requirement-state">Estado</FieldLabel>
                <select
                  id="requirement-state"
                  value={stateFilter}
                  onChange={(event) => {
                    setStateFilter(event.target.value as RequirementState | "ALL");
                    setCursors([undefined]);
                    setRequirementsLoading(true);
                  }}
                  className="h-10 rounded-md border border-input bg-background px-3 text-sm outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
                >
                  <option value="ALL">Todos os estados</option>
                  <option value="DRAFT">Rascunho</option>
                </select>
              </Field>
              <Button type="submit" variant="outline" aria-label="Pesquisar">
                <Search aria-hidden="true" />
                Pesquisar
              </Button>
            </form>
          </CardContent>
        </Card>

        {requirementsError && (
          <Alert variant="destructive">
            <AlertTitle>Não foi possível carregar as histórias</AlertTitle>
            <AlertDescription>{requirementsError}</AlertDescription>
          </Alert>
        )}
        {requirementsLoading ? (
          <p role="status" className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
            Carregando histórias…
          </p>
        ) : requirementsError ? (
          <Button type="button" variant="outline" onClick={() => {
            setRequirementsError("");
            setRequirementsLoading(true);
            setReloadRequirements((value) => value + 1);
          }}>
            Tentar novamente
          </Button>
        ) : requirements.length ? (
          <ul className="grid gap-3">
            {requirements.map((requirement) => (
              <li key={requirement.id}>
                <Link
                  href={`/workspaces/${workspaceId}/projects/${project.id}/requirements/${requirement.id}`}
                  className="block rounded-xl border border-border bg-card p-5 hover:border-primary/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <span className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium">{requirement.title}</span>
                    <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-primary">
                      Rascunho · v{requirement.revision}
                    </span>
                  </span>
                  <span className="mt-2 block line-clamp-2 text-sm leading-6 text-muted-foreground">
                    {requirement.story}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <Card className="border-dashed shadow-none">
            <CardContent className="p-6 text-sm text-muted-foreground">
              Nenhuma história corresponde à busca. Cadastre uma nova história abaixo.
            </CardContent>
          </Card>
        )}

        <div className="flex items-center gap-3">
          {cursors.length > 1 && (
            <Button
              type="button"
              variant="outline"
              disabled={requirementsLoading}
              onClick={() => {
                setRequirementsLoading(true);
                setCursors((values) => values.slice(0, -1));
              }}
            >
              Página anterior
            </Button>
          )}
          {nextCursor && !requirementsLoading && !requirementsError && (
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setRequirementsLoading(true);
                setCursors((values) => [...values, nextCursor]);
              }}
            >
              Próxima página
            </Button>
          )}
        </div>
      </section>

      {(createError || createMessage) && (
        <Alert variant={createError ? "destructive" : "default"}>
          <AlertTitle>{createError ? "Não foi possível criar" : "Pronto"}</AlertTitle>
          <AlertDescription>{createError || createMessage}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <Plus aria-hidden="true" className="size-5 text-primary" />
            Nova história
          </CardTitle>
          <CardDescription>A criação grava a versão 1 e o contexto atual do projeto.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={handleCreateRequirement} aria-busy={creatingRequirement}>
            <Field>
              <FieldLabel htmlFor="requirement-title">Título</FieldLabel>
              <Input
                id="requirement-title"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                maxLength={150}
                required
                disabled={creatingRequirement}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="requirement-story">História</FieldLabel>
              <textarea
                id="requirement-story"
                value={story}
                onChange={(event) => setStory(event.target.value)}
                maxLength={10_000}
                rows={5}
                required
                disabled={creatingRequirement}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
                placeholder="Como pessoa usuária, quero…"
              />
              <FieldDescription>Até 10.000 caracteres.</FieldDescription>
            </Field>
            <Button type="submit" disabled={creatingRequirement || !title.trim() || !story.trim()}>
              {creatingRequirement ? "Criando…" : "Criar história"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
