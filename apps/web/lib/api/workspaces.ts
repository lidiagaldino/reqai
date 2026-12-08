import { apiRequest, apiRequestAllPages } from "@/lib/api/request";

export { ApiRequestError as WorkspaceApiError } from "@/lib/api/request";

export type WorkspaceRole = "OWNER" | "MEMBER";

export type Workspace = {
  id: string;
  name: string;
  role: WorkspaceRole;
  created_at: string;
};

export type WorkspaceMember = {
  user_id: string;
  email: string;
  role: WorkspaceRole;
  created_at: string;
};

export function fetchWorkspaces(accessToken: string): Promise<Workspace[]> {
  return apiRequestAllPages<Workspace>("/workspaces", accessToken);
}

export function createWorkspace(accessToken: string, name: string): Promise<Workspace> {
  return apiRequest<Workspace>("/workspaces", accessToken, {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function updateWorkspace(
  accessToken: string,
  workspaceId: string,
  name: string,
): Promise<Workspace> {
  return apiRequest<Workspace>(`/workspaces/${encodeURIComponent(workspaceId)}`, accessToken, {
    method: "PATCH",
    body: JSON.stringify({ name }),
  });
}

export function fetchWorkspaceMembers(
  accessToken: string,
  workspaceId: string,
): Promise<WorkspaceMember[]> {
  return apiRequestAllPages<WorkspaceMember>(
    `/workspaces/${encodeURIComponent(workspaceId)}/members`,
    accessToken,
  );
}

export function addWorkspaceMember(
  accessToken: string,
  workspaceId: string,
  email: string,
): Promise<WorkspaceMember> {
  return apiRequest<WorkspaceMember>(
    `/workspaces/${encodeURIComponent(workspaceId)}/members`,
    accessToken,
    { method: "POST", body: JSON.stringify({ email }) },
  );
}

export function removeWorkspaceMember(
  accessToken: string,
  workspaceId: string,
  userId: string,
): Promise<void> {
  return apiRequest<void>(
    `/workspaces/${encodeURIComponent(workspaceId)}/members/${encodeURIComponent(userId)}`,
    accessToken,
    { method: "DELETE" },
  );
}
