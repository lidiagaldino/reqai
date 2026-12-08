"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, CircleHelp, LoaderCircle, ShieldAlert, Sparkles } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiRequestError } from "@/lib/api/request";
import { createAnalysis, fetchAnalysesPage, fetchAnalysis, type Analysis, type AnalysisEvidence } from "@/lib/api/analyses";

const dimensionLabels = {
  CLARITY: "Clareza",
  COMPLETENESS: "Completude",
  CONSISTENCY: "Consistência",
  TESTABILITY: "Testabilidade",
  ATOMICITY: "Atomicidade",
};
const severityLabels = { LOW: "Baixa", MEDIUM: "Média", HIGH: "Alta" };
const issueLabels = {
  AMBIGUITY: "Ambiguidade",
  VAGUENESS: "Vagueza",
  OMISSION: "Lacuna",
  INCONSISTENCY: "Inconsistência",
  UNTESTABLE: "Não testável",
  NON_ATOMIC: "Não atômico",
};
const originLabels = { EXPLICIT: "Explícito", INFERRED: "Inferido", SUGGESTED: "Sugerido pela IA" };
const evidenceSourceLabels = { title: "Título", story: "História", context: "Contexto" };

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function explainRequestError(error: unknown): string {
  if (error instanceof ApiRequestError) {
    if (error.status === 429) return "O limite diário de análises foi atingido. Tente novamente amanhã.";
    if (error.status === 504 || error.code === "LLM_TIMEOUT") {
      return "A análise excedeu o tempo limite. Você pode tentar novamente.";
    }
    return error.message;
  }
  return "Não foi possível comunicar com o ReqAI. Verifique sua conexão e tente novamente.";
}

function explainAnalysisFailure(code: string | undefined, fallback: string | null): string {
  const messages: Record<string, string> = {
    LLM_TIMEOUT: "O provedor excedeu o tempo limite. Tente novamente quando estiver disponível.",
    LLM_RATE_LIMITED: "O provedor atingiu o limite de requisições. Tente novamente mais tarde.",
    LLM_UNAVAILABLE: "O provedor está indisponível no momento. Tente novamente mais tarde.",
    LLM_INVALID_REQUEST: "Gemini recusou os parâmetros ou o schema de saída. O texto da história pode não ser a causa.",
    LLM_AUTHENTICATION_FAILED: "A chave de API do Gemini foi recusada. Confira GEMINI_API_KEY e o projeto associado.",
    LLM_ACCESS_DENIED: "O projeto da chave não tem acesso ao modelo ou à API do Gemini. Confira as permissões no AI Studio.",
    LLM_MODEL_UNAVAILABLE: "O modelo Gemini configurado não foi encontrado ou está indisponível. Confira GEMINI_MODEL.",
    LLM_REQUEST_REJECTED: "Gemini recusou a solicitação por um motivo não classificado. A mensagem não confirma que a história esteja errada.",
    LLM_INVALID_RESPONSE: "O provedor retornou um resultado inválido. Tente novamente.",
    LLM_OUTPUT_INCOMPLETE: "Gemini interrompeu a resposta antes de concluí-la. Confira MAX_OUTPUT_TOKENS; aumentar esse valor pode consumir mais tokens.",
    LLM_OUTPUT_SCHEMA_INVALID: "A saída recebida não correspondeu ao formato esperado. O conteúdo bruto foi descartado por segurança.",
    LLM_OUTPUT_EVIDENCE_INVALID: "A análise trouxe evidência que não aparece literalmente nesta versão do requisito.",
  };
  return (code && messages[code]) || fallback || "O resultado não está disponível.";
}

function EvidenceList({ items }: { items: AnalysisEvidence[] }) {
  if (!items.length) return null;
  return (
    <ul className="space-y-2" aria-label="Evidências">
      {items.map((evidence, index) => (
        <li key={`${evidence.source}-${index}`} className="rounded-md border-l-2 border-primary/50 bg-muted/50 px-3 py-2 text-sm">
          <span className="mb-1 block text-xs font-medium text-muted-foreground">{evidenceSourceLabels[evidence.source]}</span>
          <blockquote>“{evidence.quote}”</blockquote>
        </li>
      ))}
    </ul>
  );
}

function SeverityPill({ severity }: { severity: "LOW" | "MEDIUM" | "HIGH" }) {
  const tone = severity === "HIGH"
    ? "bg-red-100 text-red-800"
    : severity === "MEDIUM"
      ? "bg-amber-100 text-amber-900"
      : "bg-emerald-100 text-emerald-900";
  return <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}>{severityLabels[severity]}</span>;
}

export type ClarificationAnswer = { questionId: string; question: string; answer: string };

function AnalysisResults({
  analysis,
  versionNumber,
  onIncorporateClarifications,
}: {
  analysis: Analysis;
  versionNumber: number;
  onIncorporateClarifications?: (sourceAnalysisId: string, sourceVersionNumber: number, answers: ClarificationAnswer[]) => boolean;
}) {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [clarificationFeedback, setClarificationFeedback] = useState("");
  const result = analysis.result;
  if (analysis.status === "PROCESSANDO") {
    return <p role="status" className="text-sm text-muted-foreground">A análise desta versão ainda está em processamento.</p>;
  }
  if (analysis.status === "FALHA" || !result) {
    const isTimeout = analysis.error?.code === "LLM_TIMEOUT";
    const isRateLimited = analysis.error?.code === "LLM_RATE_LIMITED";
    const rejectionTitles: Record<string, string> = {
      LLM_INVALID_REQUEST: "Parâmetros ou schema recusados",
      LLM_AUTHENTICATION_FAILED: "Falha na chave de API",
      LLM_ACCESS_DENIED: "Acesso ao Gemini negado",
      LLM_MODEL_UNAVAILABLE: "Modelo Gemini indisponível",
      LLM_REQUEST_REJECTED: "Solicitação recusada pelo Gemini",
      LLM_OUTPUT_INCOMPLETE: "Resposta interrompida",
      LLM_OUTPUT_SCHEMA_INVALID: "Formato da resposta inválido",
      LLM_OUTPUT_EVIDENCE_INVALID: "Evidência não confirmada",
    };
    return (
      <Alert variant="destructive" role="alert">
        <AlertCircle aria-hidden="true" />
        <AlertTitle>{isTimeout ? "Tempo limite excedido" : isRateLimited ? "Provedor temporariamente limitado" : rejectionTitles[analysis.error?.code ?? ""] ?? "Análise não concluída"}</AlertTitle>
        <AlertDescription>{explainAnalysisFailure(analysis.error?.code, analysis.error?.message ?? null)}</AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-6" aria-label="Resultado da análise">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {result.quality.map((item) => (
          <Card key={item.dimension}>
            <CardContent className="p-4">
              <p className="text-xs font-medium text-muted-foreground">{dimensionLabels[item.dimension]}</p>
              <p className="mt-1 text-2xl font-semibold">{item.score === null ? "N/A" : `${item.score}/5`}</p>
              <p className="mt-2 text-xs leading-5 text-muted-foreground">{item.justification}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <section aria-labelledby="analysis-issues-heading" className="space-y-3">
        <h3 id="analysis-issues-heading" className="text-lg font-semibold">Pontos de atenção <span className="text-sm font-normal text-muted-foreground">({result.issues.length})</span></h3>
        {result.issues.length ? result.issues.map((issue) => (
          <Card key={issue.id}>
            <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3 space-y-0">
              <div className="space-y-1">
                <CardTitle className="text-base">{issueLabels[issue.type]}</CardTitle>
                <CardDescription>{issue.description}</CardDescription>
              </div>
              <SeverityPill severity={issue.severity} />
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              {issue.evidence.length > 0 ? <EvidenceList items={issue.evidence} /> : (
                <p className="rounded-md bg-amber-50 px-3 py-2 text-amber-950"><strong>Informação ausente:</strong> {issue.missing_information}</p>
              )}
              <p><strong>Impacto:</strong> {issue.impact}</p>
              <p><strong>Sugestão:</strong> {issue.suggestion}</p>
            </CardContent>
          </Card>
        )) : <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Nenhum ponto de atenção foi identificado nesta análise.</p>}
      </section>

      <section aria-labelledby="analysis-criteria-heading" className="space-y-3">
        <h3 id="analysis-criteria-heading" className="text-lg font-semibold">Critérios de aceite BDD <span className="text-sm font-normal text-muted-foreground">({result.criteria.length})</span></h3>
        {result.criteria.length ? result.criteria.map((criterion) => (
          <Card key={criterion.id}>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="text-base">{criterion.title}</CardTitle>
                <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${criterion.origin === "EXPLICIT" ? "bg-emerald-100 text-emerald-900" : criterion.origin === "INFERRED" ? "bg-amber-100 text-amber-900" : "bg-violet-100 text-violet-900"}`}>
                  {originLabels[criterion.origin]}
                </span>
              </div>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="rounded-lg bg-muted/50 p-4">
                <p><strong>Dado</strong> {criterion.given.join("; ")}</p>
                <p className="mt-2"><strong>Quando</strong> {criterion.when}</p>
                <div className="mt-2"><strong>Então</strong><ul className="list-inside list-disc">{criterion.then.map((then) => <li key={then}>{then}</li>)}</ul></div>
              </div>
              {criterion.assumptions.length > 0 && <p><strong>Hipóteses:</strong> {criterion.assumptions.join("; ")}</p>}
              <EvidenceList items={criterion.evidence} />
            </CardContent>
          </Card>
        )) : <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Esta análise não propôs critérios de aceite.</p>}
      </section>

      <section aria-labelledby="analysis-risks-heading" className="space-y-3">
        <h3 id="analysis-risks-heading" className="text-lg font-semibold">Riscos e mitigações <span className="text-sm font-normal text-muted-foreground">({result.risks.length})</span></h3>
        {result.risks.length ? result.risks.map((risk) => (
          <Card key={risk.id}>
            <CardHeader className="flex flex-row items-start justify-between gap-3 space-y-0">
              <div className="space-y-1"><CardTitle className="text-base">{risk.description}</CardTitle><CardDescription>{risk.category}</CardDescription></div>
              <SeverityPill severity={risk.severity} />
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p><strong>Impacto:</strong> {risk.impact}</p>
              <p><strong>Justificativa:</strong> {risk.justification}</p>
              <p><strong>Mitigação:</strong> {risk.mitigation}</p>
            </CardContent>
          </Card>
        )) : <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Nenhum risco potencial foi registrado.</p>}
      </section>

      <section aria-labelledby="analysis-questions-heading" className="space-y-3">
        <h3 id="analysis-questions-heading" className="text-lg font-semibold">Perguntas para esclarecimento <span className="text-sm font-normal text-muted-foreground">({result.questions.length})</span></h3>
        {result.questions.length ? result.questions.map((item) => (
          <div key={item.id} className="flex gap-3 rounded-lg border p-4 text-sm">
            <CircleHelp aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-primary" />
            <div className="w-full space-y-2">
              <p>{item.question}</p>
              <p className="text-xs text-muted-foreground">{item.blocking_suggested ? "Esclarecimento sugerido como bloqueante" : "Esclarecimento recomendado"}</p>
              <label htmlFor={`clarification-${analysis.id}-${item.id}`} className="block text-xs font-medium">Resposta da equipe</label>
              <textarea
                id={`clarification-${analysis.id}-${item.id}`}
                value={answers[item.id] ?? ""}
                onChange={(event) => {
                  setAnswers((current) => ({ ...current, [item.id]: event.target.value }));
                  setClarificationFeedback("");
                }}
                maxLength={2_000}
                rows={3}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs outline-none focus-visible:ring-[3px] focus-visible:ring-ring/40"
              />
            </div>
          </div>
        )) : <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">Nenhuma pergunta de esclarecimento foi indicada.</p>}
        {result.questions.length > 0 && onIncorporateClarifications && (
          <div className="space-y-2">
            <Button
              type="button"
              variant="outline"
              disabled={!result.questions.some((item) => answers[item.id]?.trim())}
              onClick={() => {
                const answered = result.questions.flatMap((item) => {
                  const answer = answers[item.id]?.trim();
                  return answer ? [{ questionId: item.id, question: item.question, answer }] : [];
                });
                const incorporated = onIncorporateClarifications(analysis.id, versionNumber, answered);
                setClarificationFeedback(incorporated
                  ? "Respostas inseridas no editor. Revise o texto e salve para criar uma nova versão."
                  : "Não foi possível inserir as respostas. Revise o tamanho do texto da história.");
              }}
            >
              Incorporar respostas no editor
            </Button>
            {clarificationFeedback && <p role="status" className="text-sm text-muted-foreground">{clarificationFeedback}</p>}
          </div>
        )}
      </section>

      {result.limitations.length > 0 && (
        <Alert>
          <AlertTitle>Limitações desta análise</AlertTitle>
          <AlertDescription><ul className="list-inside list-disc">{result.limitations.map((item) => <li key={item}>{item}</li>)}</ul></AlertDescription>
        </Alert>
      )}
    </div>
  );
}

export function AnalysisPanel({
  accessToken,
  requirementId,
  versionId,
  versionNumber,
  selectedAnalysisId = null,
  onAnalysisCreated,
  onIncorporateClarifications,
}: {
  accessToken: string;
  requirementId: string;
  versionId: string;
  versionNumber: number;
  selectedAnalysisId?: string | null;
  onAnalysisCreated?: (analysis: Analysis) => void;
  onIncorporateClarifications?: (sourceAnalysisId: string, sourceVersionNumber: number, answers: ClarificationAnswer[]) => boolean;
}) {
  const [analysisRecord, setAnalysisRecord] = useState<{
    versionId: string;
    analysis: Analysis | null;
  } | null>(null);
  const [loadedRequestKey, setLoadedRequestKey] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{ versionId: string; message: string } | null>(null);
  const idempotencyKey = useRef<{ versionId: string; value: string } | null>(null);
  const [reload, setReload] = useState(0);
  const requestKey = `${versionId}:${selectedAnalysisId ?? "latest"}:${reload}`;
  const loadingHistory = loadedRequestKey !== requestKey;
  const analysis = analysisRecord?.versionId === versionId
    && (!selectedAnalysisId || analysisRecord.analysis?.id === selectedAnalysisId)
    ? analysisRecord.analysis
    : null;
  const pollingAnalysisId = analysis?.status === "PROCESSANDO" ? analysis.id : null;
  const visibleError = error?.versionId === versionId ? error.message : "";

  useEffect(() => {
    if (!pollingAnalysisId) return;
    let active = true;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      timer = setTimeout(async () => {
        attempts += 1;
        try {
          const latest = await fetchAnalysis(accessToken, pollingAnalysisId);
          if (!active) return;
          setAnalysisRecord({ versionId, analysis: latest });
          if (latest.status === "PROCESSANDO" && attempts < 60) {
            void poll();
          } else if (latest.status === "PROCESSANDO") {
            setError({ versionId, message: "A análise continua em processamento. Atualize o resultado em instantes." });
          } else {
            setError(null);
          }
        } catch (requestError) {
          if (active) setError({ versionId, message: explainRequestError(requestError) });
        }
      }, 1_000);
    };
    void poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [accessToken, pollingAnalysisId, versionId]);

  useEffect(() => {
    let active = true;
    const load = selectedAnalysisId
      ? fetchAnalysis(accessToken, selectedAnalysisId).then((item) => ({ item }))
      : fetchAnalysesPage(accessToken, requirementId, versionId).then((page) => ({ item: page.items[0] ?? null }));
    void load
      .then(({ item }) => {
        if (!active) return;
        setAnalysisRecord({ versionId, analysis: item });
        setLoadedRequestKey(`${versionId}:${selectedAnalysisId ?? "latest"}:${reload}`);
        setError(null);
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        setError({ versionId, message: explainRequestError(requestError) });
        setLoadedRequestKey(`${versionId}:${selectedAnalysisId ?? "latest"}:${reload}`);
      });
    return () => { active = false; };
  }, [accessToken, reload, requirementId, selectedAnalysisId, versionId]);

  async function handleAnalyze() {
    if (submitting) return;
    const requestedVersionId = versionId;
    setSubmitting(true);
    setError(null);
    if (idempotencyKey.current?.versionId !== requestedVersionId) {
      idempotencyKey.current = { versionId: requestedVersionId, value: crypto.randomUUID() };
    }
    try {
      const created = await createAnalysis(
        accessToken,
        requirementId,
        requestedVersionId,
        idempotencyKey.current.value,
      );
      idempotencyKey.current = null;
      setAnalysisRecord({ versionId: requestedVersionId, analysis: created });
      setLoadedRequestKey(`${requestedVersionId}:${selectedAnalysisId ?? "latest"}:${reload}`);
      onAnalysisCreated?.(created);
    } catch (requestError) {
      setError({ versionId: requestedVersionId, message: explainRequestError(requestError) });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section aria-labelledby="analysis-panel-heading" className="space-y-4" aria-busy={loadingHistory || submitting}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="analysis-panel-heading" className="text-xl font-semibold">Análise da versão {versionNumber}</h2>
          <p className="mt-1 text-sm text-muted-foreground">A análise considera o título, a história e o contexto desta versão imutável.</p>
        </div>
        <Button
          type="button"
          onClick={() => void handleAnalyze()}
          disabled={loadingHistory || submitting || (analysis !== null && analysis.status !== "FALHA")}
        >
        {submitting || analysis?.status === "PROCESSANDO" ? <><LoaderCircle aria-hidden="true" className="animate-spin" /> {submitting ? "Analisando…" : "Em processamento…"}</> : <><Sparkles aria-hidden="true" /> {analysis?.status === "FALHA" ? "Tentar novamente" : analysis ? "Análise concluída" : "Analisar história"}</>}
        </Button>
      </div>

      <Alert>
        <ShieldAlert aria-hidden="true" />
        <AlertTitle>Use conteúdo autorizado</AlertTitle>
        <AlertDescription>Esta análise envia o conteúdo da versão ao provedor configurado. No modo Gemini, use apenas dados sintéticos ou autorizados para esse processamento.</AlertDescription>
      </Alert>

      {loadingHistory && <p role="status" className="text-sm text-muted-foreground">Verificando análises existentes…</p>}
      {!loadingHistory && visibleError && <Alert variant="destructive" role="alert"><AlertTitle>Não foi possível carregar ou iniciar a análise</AlertTitle><AlertDescription>{visibleError}<Button type="button" variant="link" className="h-auto px-0" onClick={() => setReload((value) => value + 1)}>Carregar novamente</Button></AlertDescription></Alert>}
      {!loadingHistory && !visibleError && !analysis && (
        <Card><CardContent className="flex flex-col items-center gap-3 p-8 text-center">
          <Sparkles aria-hidden="true" className="size-8 text-primary" />
          <div><p className="font-medium">Esta versão ainda não tem análise</p><p className="mt-1 text-sm text-muted-foreground">Inicie uma análise para ver os indicadores, os critérios e os riscos.</p></div>
        </CardContent></Card>
      )}
      {analysis && (
        <div className="space-y-4">
          {analysis.is_fake && <Alert><AlertTitle>Resultado de desenvolvimento</AlertTitle><AlertDescription>Este resultado veio do provider fake determinístico e não representa uma análise de IA.</AlertDescription></Alert>}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Resumo</CardTitle>
              <CardDescription>{analysis.result?.summary ?? "A análise não produziu um resultado."}</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
              <p><strong>Modelo:</strong> {analysis.model_id}</p>
              <p><strong>Versão analisada:</strong> v{versionNumber}</p>
              <p><strong>Iniciada em:</strong> {formatDate(analysis.started_at)}</p>
              <p><strong>Duração:</strong> {analysis.latency_ms === null ? "Indisponível" : `${(analysis.latency_ms / 1000).toFixed(1)} s`}</p>
            </CardContent>
          </Card>
          <AnalysisResults
            key={analysis.id}
            analysis={analysis}
            versionNumber={versionNumber}
            onIncorporateClarifications={onIncorporateClarifications}
          />
        </div>
      )}
    </section>
  );
}
