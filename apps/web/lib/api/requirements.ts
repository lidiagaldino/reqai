import { apiRequest, type Page } from "@/lib/api/request";

export type RequirementState = "DRAFT";

export type RequirementVersion = {
  id: string;
  requirement_id: string;
  number: number;
  title: string;
  story: string;
  context_snapshot: string;
  content_hash: string;
  created_by: string;
  author_email: string;
  created_at: string;
};

export type Requirement = {
  id: string;
  project_id: string;
  state: RequirementState;
  revision: number;
  current_version: RequirementVersion;
  created_by: string;
  created_at: string;
};

export type RequirementSummary = {
  id: string;
  project_id: string;
  state: RequirementState;
  revision: number;
  version_id: string;
  title: string;
  story: string;
  created_at: string;
};

export function createRequirement(
  accessToken: string,
  projectId: string,
  input: { title: string; story: string },
): Promise<Requirement> {
  return apiRequest<Requirement>(
    `/projects/${encodeURIComponent(projectId)}/requirements`,
    accessToken,
    { method: "POST", body: JSON.stringify(input) },
  );
}

export function fetchRequirementPage(
  accessToken: string,
  projectId: string,
  options: { q?: string; state?: RequirementState; limit?: number; cursor?: string },
): Promise<Page<RequirementSummary>> {
  const query = new URLSearchParams({ limit: String(options.limit ?? 20) });
  if (options.q?.trim()) query.set("q", options.q.trim());
  if (options.state) query.set("state", options.state);
  if (options.cursor) query.set("cursor", options.cursor);
  return apiRequest<Page<RequirementSummary>>(
    `/projects/${encodeURIComponent(projectId)}/requirements?${query}`,
    accessToken,
  );
}

export function fetchRequirement(accessToken: string, requirementId: string): Promise<Requirement> {
  return apiRequest<Requirement>(
    `/requirements/${encodeURIComponent(requirementId)}`,
    accessToken,
  );
}

export function updateRequirement(
  accessToken: string,
  requirementId: string,
  input: { title: string; story: string; baseVersionId: string; revision: number },
): Promise<Requirement> {
  return apiRequest<Requirement>(
    `/requirements/${encodeURIComponent(requirementId)}`,
    accessToken,
    {
      method: "PUT",
      body: JSON.stringify({
        title: input.title,
        story: input.story,
        base_version_id: input.baseVersionId,
        revision: input.revision,
      }),
    },
  );
}

export function fetchRequirementVersionsPage(
  accessToken: string,
  requirementId: string,
  limit = 20,
  cursor?: string,
): Promise<Page<RequirementVersion>> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (cursor) query.set("cursor", cursor);
  return apiRequest<Page<RequirementVersion>>(
    `/requirements/${encodeURIComponent(requirementId)}/versions?${query}`,
    accessToken,
  );
}
