"use client";

import { useEffect, useState } from "react";
import { History } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchAnalysesPage, type Analysis } from "@/lib/api/analyses";
import { ApiRequestError } from "@/lib/api/request";
import { compareAnalysisIssues } from "./analysis-comparison";

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

const statusLabels = {
  CONCLUIDA: "Concluída",
  FALHA: "Falhou",
  PROCESSANDO: "Em processamento",
};

const changeLabels = {
  PERSISTENT: "Persistente",
  NOT_REAPPEARED: "Não reaparece · possivelmente resolvido",
  NEW: "Novo nesta análise",
};

export function AnalysisHistory({
  accessToken,
  requirementId,
  currentVersionId,
  previousVersionId,
  currentVersionNumber,
  versionNumbers,
  selectedAnalysisId,
  reloadKey,
  onSelectAnalysis,
}: {
  accessToken: string;
  requirementId: string;
  currentVersionId: string;
  previousVersionId: string | null;
  currentVersionNumber: number;
  versionNumbers: Map<string, number>;
  selectedAnalysisId: string | null;
  reloadKey: number;
  onSelectAnalysis: (analysis: Analysis) => void;
}) {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loadedReloadKey, setLoadedReloadKey] = useState<number | null>(null);
  const loading = loadedReloadKey !== reloadKey;
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    void fetchAnalysesPage(accessToken, requirementId)
      .then((page) => {
        if (!active) return;
        setAnalyses(page.items);
        setNextCursor(page.next_cursor);
        setError("");
        setLoadedReloadKey(reloadKey);
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setError(requestError instanceof ApiRequestError
          ? requestError.message
          : "Não foi possível carregar o histórico de análises.");
        setLoadedReloadKey(reloadKey);
      });
    return () => { active = false; };
  }, [accessToken, reloadKey, requirementId]);

  async function loadMore() {
    if (!nextCursor || loadingMore) return;
    setLoadingMore(true);
    setError("");
    try {
      const page = await fetchAnalysesPage(accessToken, requirementId, undefined, 20, nextCursor);
      setAnalyses((current) => [...current, ...page.items]);
      setNextCursor(page.next_cursor);
    } catch (requestError) {
      setError(requestError instanceof ApiRequestError
        ? requestError.message
        : "Não foi possível carregar análises anteriores.");
    } finally {
      setLoadingMore(false);
    }
  }

  const currentAnalysis = analyses.find(
    (analysis) => analysis.version_id === currentVersionId && analysis.status === "CONCLUIDA" && analysis.result,
  );
  const previousAnalysis = previousVersionId
    ? analyses.find(
      (analysis) => analysis.version_id === previousVersionId && analysis.status === "CONCLUIDA" && analysis.result,
    )
    : undefined;
  const comparison = currentAnalysis && previousAnalysis
    ? compareAnalysisIssues(previousAnalysis, currentAnalysis)
    : null;
  const previousVersionNumber = previousVersionId ? versionNumbers.get(previousVersionId) : undefined;

  return (
    <section aria-labelledby="analysis-history-heading" className="space-y-4">
      <div className="flex items-center gap-2">
        <History aria-hidden="true" className="size-5 text-primary" />
        <h2 id="analysis-history-heading" className="text-xl font-semibold">Histórico de análises</h2>
      </div>

      {error && <Alert variant="destructive" role="alert"><AlertTitle>Falha no histórico</AlertTitle><AlertDescription>{error}</AlertDescription></Alert>}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Comparação do refinamento</CardTitle>
          <CardDescription>
            {previousVersionNumber
              ? `Última análise concluída da versão ${previousVersionNumber} e da versão ${currentVersionNumber}.`
              : "A comparação requer uma versão anterior disponível."}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {comparison ? (
            <>
              <Alert>
                <AlertTitle>Interprete como uma pista para revisão</AlertTitle>
                <AlertDescription>
                  A correspondência compara tipo e evidência literal ou informação ausente normalizados. “Não reaparece” não confirma que o problema foi resolvido nem que houve melhoria; revise os dois resultados.
                </AlertDescription>
              </Alert>
              {comparison.length ? (
                <ul className="space-y-2" aria-label="Diferenças entre análises">
                  {comparison.map(({ status, issue }, index) => (
                    <li key={`${status}-${issue.id}-${index}`} className="rounded-lg border p-3 text-sm">
                      <span className={`mb-1 inline-flex rounded-full px-2 py-1 text-xs font-semibold ${status === "PERSISTENT" ? "bg-amber-100 text-amber-950" : status === "NEW" ? "bg-violet-100 text-violet-950" : "bg-emerald-100 text-emerald-950"}`}>
                        {changeLabels[status]}
                      </span>
                      <p className="font-medium">{issue.description}</p>
                      {issue.missing_information && <p className="mt-1 text-muted-foreground">Informação ausente: {issue.missing_information}</p>}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Nenhum ponto de atenção foi listado em ambas as análises. Isso, por si só, não atesta qualidade ou melhoria.</p>
              )}
            </>
          ) : loading ? (
            <p role="status" className="text-sm text-muted-foreground">Carregando análises para comparar…</p>
          ) : previousVersionId && nextCursor ? (
            <p className="text-sm text-muted-foreground">Uma análise da versão anterior pode estar em páginas mais antigas. Use “Carregar análises anteriores” no histórico abaixo.</p>
          ) : (
            <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
              {previousVersionId
                ? "A comparação aparecerá quando as duas versões tiverem uma análise concluída."
                : "Ainda não há duas versões consecutivas disponíveis para comparar."}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Execuções</CardTitle>
          <CardDescription>Selecione uma execução para abrir o resultado vinculado à versão original.</CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p role="status" className="text-sm text-muted-foreground">Carregando histórico…</p>
          ) : analyses.length ? (
            <ol className="space-y-2">
              {analyses.map((analysis) => {
                const versionNumber = versionNumbers.get(analysis.version_id);
                return (
                  <li key={analysis.id}>
                    <button
                      type="button"
                      aria-pressed={selectedAnalysisId === analysis.id}
                      onClick={() => onSelectAnalysis(analysis)}
                      className={`w-full rounded-lg border p-3 text-left text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${selectedAnalysisId === analysis.id ? "border-primary bg-indigo-50" : "hover:bg-muted"}`}
                    >
                      <span className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-medium">Versão {versionNumber ?? analysis.version_id.slice(0, 8)} · {statusLabels[analysis.status]}</span>
                        <span className="text-xs text-muted-foreground">{formatDate(analysis.started_at)}</span>
                      </span>
                      <span className="mt-1 block text-xs text-muted-foreground">{analysis.model_id} · {analysis.provider}{analysis.is_fake ? " · fake determinístico" : ""}</span>
                    </button>
                  </li>
                );
              })}
            </ol>
          ) : (
            <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Este requisito ainda não tem análises.</p>
          )}
          {nextCursor && !loading && (
            <Button type="button" variant="outline" className="mt-3 w-full" disabled={loadingMore} onClick={() => void loadMore()}>
              {loadingMore ? "Carregando…" : "Carregar análises anteriores"}
            </Button>
          )}
        </CardContent>
      </Card>
    </section>
  );
}
