import { apiRequest } from "@/lib/api/request";

export type Project = {
  id: string;
  workspace_id: string;
  name: string;
  context: string;
  revision: number;
  created_by: string;
  created_at: string;
};

export type ProjectSummary = Omit<Project, "context">;
export type Page<T> = { items: T[]; next_cursor: string | null };

export function createProject(
  accessToken: string,
  workspaceId: string,
  input: { name: string; context: string },
): Promise<Project> {
  return apiRequest<Project>(
    `/workspaces/${encodeURIComponent(workspaceId)}/projects`,
    accessToken,
    { method: "POST", body: JSON.stringify(input) },
  );
}

export function fetchProjectPage(
  accessToken: string,
  workspaceId: string,
  limit = 20,
  cursor?: string,
): Promise<Page<ProjectSummary>> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (cursor) query.set("cursor", cursor);
  return apiRequest<Page<ProjectSummary>>(
    `/workspaces/${encodeURIComponent(workspaceId)}/projects?${query}`,
    accessToken,
  );
}

export function fetchProject(accessToken: string, projectId: string): Promise<Project> {
  return apiRequest<Project>(`/projects/${encodeURIComponent(projectId)}`, accessToken);
}

export function updateProject(
  accessToken: string,
  projectId: string,
  input: { name: string; context: string; revision: number },
): Promise<Project> {
  return apiRequest<Project>(`/projects/${encodeURIComponent(projectId)}`, accessToken, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export function deleteProject(accessToken: string, projectId: string): Promise<void> {
  return apiRequest<void>(`/projects/${encodeURIComponent(projectId)}`, accessToken, {
    method: "DELETE",
  });
}
