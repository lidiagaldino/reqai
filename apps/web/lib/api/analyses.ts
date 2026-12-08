import { apiRequest, type Page } from "@/lib/api/request";

export type AnalysisSeverity = "LOW" | "MEDIUM" | "HIGH";
export type AnalysisStatus = "PROCESSANDO" | "CONCLUIDA" | "FALHA";
export type AnalysisEvidence = {
  source: "title" | "story" | "context";
  quote: string;
};

export type AnalysisResult = {
  summary: string;
  limitations: string[];
  quality: {
    dimension: "CLARITY" | "COMPLETENESS" | "CONSISTENCY" | "TESTABILITY" | "ATOMICITY";
    score: number | null;
    justification: string;
    evidence: AnalysisEvidence[];
  }[];
  issues: {
    id: string;
    type: "AMBIGUITY" | "VAGUENESS" | "OMISSION" | "INCONSISTENCY" | "UNTESTABLE" | "NON_ATOMIC";
    severity: AnalysisSeverity;
    evidence: AnalysisEvidence[];
    missing_information: string | null;
    description: string;
    impact: string;
    suggestion: string;
  }[];
  criteria: {
    id: string;
    title: string;
    given: string[];
    when: string;
    then: string[];
    origin: "EXPLICIT" | "INFERRED" | "SUGGESTED";
    evidence: AnalysisEvidence[];
    assumptions: string[];
    related_issue_ids: string[];
  }[];
  risks: {
    id: string;
    category: "TECHNICAL" | "BUSINESS" | "SECURITY" | "PRIVACY" | "OPERATIONAL" | "FINANCIAL";
    description: string;
    impact: string;
    severity: AnalysisSeverity;
    justification: string;
    mitigation: string;
    related_issue_ids: string[];
  }[];
  questions: {
    id: string;
    issue_ids: string[];
    question: string;
    blocking_suggested: boolean;
  }[];
};

export type Analysis = {
  id: string;
  requirement_id: string;
  version_id: string;
  status: AnalysisStatus;
  result: AnalysisResult | null;
  error: { code: string; message: string } | null;
  provider: string;
  model_id: string;
  prompt_version: string;
  schema_version: string;
  strategy: string;
  tokens_in: number | null;
  tokens_out: number | null;
  latency_ms: number | null;
  started_at: string;
  finished_at: string | null;
  is_fake: boolean;
};

export function fetchAnalysesPage(
  accessToken: string,
  requirementId: string,
  versionId?: string,
  limit = 20,
  cursor?: string,
): Promise<Page<Analysis>> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (versionId) query.set("version_id", versionId);
  if (cursor) query.set("cursor", cursor);
  return apiRequest<Page<Analysis>>(
    `/requirements/${encodeURIComponent(requirementId)}/analyses?${query}`,
    accessToken,
  );
}

export function createAnalysis(
  accessToken: string,
  requirementId: string,
  versionId: string,
  idempotencyKey: string,
): Promise<Analysis> {
  return apiRequest<Analysis>(
    `/requirements/${encodeURIComponent(requirementId)}/analyses`,
    accessToken,
    {
      method: "POST",
      headers: { "Idempotency-Key": idempotencyKey },
      body: JSON.stringify({ version_id: versionId }),
    },
  );
}

export function fetchAnalysis(accessToken: string, analysisId: string): Promise<Analysis> {
  return apiRequest<Analysis>(`/analyses/${encodeURIComponent(analysisId)}`, accessToken);
}
