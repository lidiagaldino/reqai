"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowLeft, History } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";
import { useWorkspaces } from "@/features/workspaces/workspace-provider";
import { AnalysisPanel, type ClarificationAnswer } from "@/features/analysis/analysis-panel";
import { AnalysisHistory } from "@/features/analysis/analysis-history";
import type { Analysis } from "@/lib/api/analyses";
import { ApiRequestError } from "@/lib/api/request";
import {
  fetchRequirement,
  fetchRequirementVersionsPage,
  updateRequirement,
  type Requirement,
  type RequirementVersion,
} from "@/lib/api/requirements";
import { fetchProject, type Project } from "@/lib/api/projects";

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function RequirementDetailPage({
  workspaceId,
  projectId,
  requirementId,
}: {
  workspaceId: string;
  projectId: string;
  requirementId: string;
}) {
  const { session } = useAuth();
  const { workspaces, isLoading: workspacesLoading } = useWorkspaces();
  const workspace = workspaces.find((item) => item.id === workspaceId);
  const accessToken = session?.access_token;
  const [project, setProject] = useState<Project | null>(null);
  const [requirement, setRequirement] = useState<Requirement | null>(null);
  const [versions, setVersions] = useState<RequirementVersion[]>([]);
  const [nextVersionCursor, setNextVersionCursor] = useState<string | null>(null);
  const [selectedVersionId, setSelectedVersionId] = useState<string | null>(null);
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [story, setStory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [reloadHistory, setReloadHistory] = useState(0);
  const [reloadAnalyses, setReloadAnalyses] = useState(0);

  useEffect(() => {
    if (!accessToken || !workspace) return;
    let active = true;
    void Promise.all([
      fetchProject(accessToken, projectId),
      fetchRequirement(accessToken, requirementId),
      fetchRequirementVersionsPage(accessToken, requirementId, 20),
    ])
      .then(async ([projectResult, requirementResult, historyPage]) => {
        if (!active) return;
        if (
          projectResult.workspace_id !== workspaceId
          || requirementResult.project_id !== projectId
        ) {
          setError("História não encontrada neste projeto.");
          return;
        }
        let allVersions = historyPage.items;
        let versionCursor = historyPage.next_cursor;
        const previousNumber = requirementResult.current_version.number - 1;
        while (
          previousNumber > 0
          && !allVersions.some((version) => version.number === previousNumber)
          && versionCursor
        ) {
          const olderPage = await fetchRequirementVersionsPage(
            accessToken,
            requirementId,
            20,
            versionCursor,
          );
          allVersions = [...allVersions, ...olderPage.items];
          versionCursor = olderPage.next_cursor;
        }
        if (!active) return;
        setProject(projectResult);
        setRequirement(requirementResult);
        setTitle(requirementResult.current_version.title);
        setStory(requirementResult.current_version.story);
        setVersions(allVersions);
        setNextVersionCursor(versionCursor);
        setSelectedVersionId(requirementResult.current_version.id);
        setError("");
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setError(
          requestError instanceof ApiRequestError
            ? requestError.message
            : "Não foi possível carregar a história. Tente novamente.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, projectId, reloadKey, reloadHistory, requirementId, workspace, workspaceId]);

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken || !requirement) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const updated = await updateRequirement(accessToken, requirement.id, {
        title: title.trim(),
        story: story.trim(),
        baseVersionId: requirement.current_version.id,
        revision: requirement.revision,
      });
      setRequirement(updated);
      setTitle(updated.current_version.title);
      setStory(updated.current_version.story);
      setSelectedVersionId(updated.current_version.id);
      setSelectedAnalysisId(null);
      setMessage(
        updated.revision === requirement.revision
          ? "Nenhuma mudança efetiva; a versão atual foi mantida."
          : `Versão ${updated.current_version.number} criada.`,
      );
      setReloadHistory((value) => value + 1);
    } catch (requestError) {
      setError(
        requestError instanceof ApiRequestError && requestError.status === 409
          ? "Esta história foi alterada por outra pessoa. Seu texto permanece no editor; recarregue a versão atual antes de salvar."
          : requestError instanceof ApiRequestError
            ? requestError.message
            : "Não foi possível salvar a história. Tente novamente.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function loadMoreVersions() {
    if (!accessToken || !requirement || !nextVersionCursor) return;
    setHistoryLoading(true);
    try {
      const page = await fetchRequirementVersionsPage(
        accessToken,
        requirement.id,
        20,
        nextVersionCursor,
      );
      setVersions((current) => [...current, ...page.items]);
      setNextVersionCursor(page.next_cursor);
    } catch (requestError) {
      setError(
        requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível carregar o histórico.",
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  async function handleSelectAnalysis(analysis: Analysis) {
    if (!accessToken || !requirement) return;
    setHistoryLoading(true);
    setError("");
    try {
      let allVersions = versions;
      let found = allVersions.find((version) => version.id === analysis.version_id);
      let cursor = nextVersionCursor;
      while (!found && cursor) {
        const page = await fetchRequirementVersionsPage(accessToken, requirement.id, 20, cursor);
        allVersions = [...allVersions, ...page.items];
        found = page.items.find((version) => version.id === analysis.version_id);
        cursor = page.next_cursor;
      }
      if (!found) {
        setError("A versão desta análise não está disponível no histórico.");
        return;
      }
      setVersions(allVersions);
      setNextVersionCursor(cursor);
      setSelectedVersionId(found.id);
      setSelectedAnalysisId(analysis.id);
    } catch (requestError) {
      setError(requestError instanceof ApiRequestError
        ? requestError.message
        : "Não foi possível abrir esta análise histórica.");
    } finally {
      setHistoryLoading(false);
    }
  }

  function incorporateClarifications(
    sourceAnalysisId: string,
    sourceVersionNumber: number,
    answers: ClarificationAnswer[],
  ): boolean {
    const clarificationBlock = [
      `Esclarecimentos da equipe (análise ${sourceAnalysisId}, versão ${sourceVersionNumber}):`,
      ...answers.flatMap(({ questionId, question, answer }) => [
        `- [${questionId}] Pergunta: ${question}`,
        `  Resposta: ${answer}`,
      ]),
    ].join("\n");
    const separator = story.trim() ? "\n\n" : "";
    const refinedStory = `${story.trimEnd()}${separator}${clarificationBlock}`;
    if (refinedStory.length > 10_000) {
      setError("As respostas ultrapassam o limite de 10.000 caracteres da história.");
      return false;
    }
    setStory(refinedStory);
    setError("");
    setMessage("Respostas inseridas no editor. Revise o texto e salve para criar uma nova versão.");
    return true;
  }

  if (workspacesLoading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando história…</p>;
  }
  if (!workspace) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>História indisponível</AlertTitle>
          <AlertDescription>Workspace não encontrado ou sem acesso.</AlertDescription>
        </Alert>
        <Link href={`/workspaces/${workspaceId}/projects/${projectId}`} className="text-sm font-medium text-primary hover:underline">
          Voltar ao projeto
        </Link>
      </div>
    );
  }
  if (loading) {
    return <p role="status" className="text-sm text-muted-foreground">Carregando história…</p>;
  }
  if (!project || !requirement) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertTitle>História indisponível</AlertTitle>
          <AlertDescription>{error || "História não encontrada ou sem acesso."}</AlertDescription>
        </Alert>
        <Link href={`/workspaces/${workspaceId}/projects/${projectId}`} className="text-sm font-medium text-primary hover:underline">
          Voltar ao projeto
        </Link>
      </div>
    );
  }

  const selectedVersion = versions.find((version) => version.id === selectedVersionId)
    ?? requirement.current_version;
  return (
    <div className="space-y-7">
      <Link href={`/workspaces/${workspaceId}/projects/${projectId}`} className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft aria-hidden="true" size={16} />
        {project.name}
      </Link>
      <header className="space-y-2">
        <p className="text-sm font-medium text-primary">{workspace.name} · {project.name}</p>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-3xl font-semibold tracking-tight">{requirement.current_version.title}</h1>
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-primary">
            Rascunho · versão {requirement.current_version.number}
          </span>
        </div>
        <p className="text-sm text-muted-foreground">O conteúdo editado cria uma versão imutável quando houver mudança efetiva.</p>
      </header>

      {(error || message) && (
        <Alert variant={error ? "destructive" : "default"}>
          <AlertTitle>{error ? "Não foi possível concluir a operação" : "Pronto"}</AlertTitle>
          <AlertDescription>{error || message}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Editor da versão atual</CardTitle>
          <CardDescription>
            Revisão {requirement.revision} · atualizada por {requirement.current_version.author_email} em {formatDate(requirement.current_version.created_at)}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={handleSave} aria-busy={saving}>
            <Field>
              <FieldLabel htmlFor="requirement-title">Título</FieldLabel>
              <Input
                id="requirement-title"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                maxLength={150}
                required
                disabled={saving}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="requirement-story">História de usuário</FieldLabel>
              <textarea
                id="requirement-story"
                value={story}
                onChange={(event) => setStory(event.target.value)}
                maxLength={10_000}
                rows={8}
                required
                disabled={saving}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
              />
              <FieldDescription>Até 10.000 caracteres. O contexto vigente é copiado ao criar a próxima versão.</FieldDescription>
            </Field>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={saving || !title.trim() || !story.trim()}>
                {saving ? "Salvando…" : "Salvar história"}
              </Button>
              {error && (
                <Button type="button" variant="outline" onClick={() => {
                  setLoading(true);
                  setError("");
                  setReloadKey((value) => value + 1);
                }}>
                  Recarregar versão atual
                </Button>
              )}
            </div>
          </form>
        </CardContent>
      </Card>

      <section aria-labelledby="history-heading" className="space-y-4">
        <div className="flex items-center gap-2">
          <History aria-hidden="true" className="size-5 text-primary" />
          <h2 id="history-heading" className="text-xl font-semibold">Histórico de versões</h2>
        </div>
        <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
          <Card>
            <CardContent className="p-3">
              {versions.length ? (
                <ol className="space-y-1">
                  {versions.map((version) => (
                    <li key={version.id}>
                      <button
                        type="button"
                        aria-pressed={selectedVersionId === version.id}
                        onClick={() => {
                          setSelectedVersionId(version.id);
                          setSelectedAnalysisId(null);
                        }}
                        className={`w-full rounded-lg px-3 py-3 text-left text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${selectedVersionId === version.id ? "bg-indigo-50 text-primary" : "hover:bg-muted"}`}
                      >
                        <span className="block font-medium">Versão {version.number}</span>
                        <span className="mt-1 block text-xs text-muted-foreground">{formatDate(version.created_at)}</span>
                      </button>
                    </li>
                  ))}
                </ol>
              ) : (
                <p role="status" className="p-3 text-sm text-muted-foreground">Carregando histórico…</p>
              )}
              {nextVersionCursor && (
                <Button
                  type="button"
                  variant="ghost"
                  className="mt-2 w-full"
                  disabled={historyLoading}
                  onClick={() => void loadMoreVersions()}
                >
                  {historyLoading ? "Carregando…" : "Mais versões"}
                </Button>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Versão {selectedVersion.number}: {selectedVersion.title}</CardTitle>
              <CardDescription>
                Autor: {selectedVersion.author_email} · {formatDate(selectedVersion.created_at)}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div>
                <h3 className="mb-2 text-sm font-semibold">História</h3>
                <p className="whitespace-pre-wrap text-sm leading-6">{selectedVersion.story}</p>
              </div>
              <div>
                <h3 className="mb-2 text-sm font-semibold">Snapshot do contexto de negócio</h3>
                <p className="whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
                  {selectedVersion.context_snapshot || "Nenhum contexto informado nesta versão."}
                </p>
              </div>
              <p className="break-all text-xs text-muted-foreground">ID da versão: {selectedVersion.id}</p>
            </CardContent>
          </Card>
        </div>
      </section>

      {accessToken && (
        <>
        <AnalysisHistory
          accessToken={accessToken}
          requirementId={requirement.id}
          currentVersionId={requirement.current_version.id}
          previousVersionId={versions.find((version) => version.number === requirement.current_version.number - 1)?.id ?? null}
          currentVersionNumber={requirement.current_version.number}
          versionNumbers={new Map(versions.map((version) => [version.id, version.number]))}
          selectedAnalysisId={selectedAnalysisId}
          reloadKey={reloadAnalyses}
          onSelectAnalysis={(analysis) => void handleSelectAnalysis(analysis)}
        />
        <AnalysisPanel
          accessToken={accessToken}
          requirementId={requirement.id}
          versionId={selectedVersion.id}
          versionNumber={selectedVersion.number}
          selectedAnalysisId={selectedAnalysisId}
          onAnalysisCreated={(analysis) => {
            setSelectedAnalysisId(analysis.id);
            setSelectedVersionId(analysis.version_id);
            setReloadAnalyses((value) => value + 1);
          }}
          onIncorporateClarifications={incorporateClarifications}
        />
        </>
      )}
    </div>
  );
}
