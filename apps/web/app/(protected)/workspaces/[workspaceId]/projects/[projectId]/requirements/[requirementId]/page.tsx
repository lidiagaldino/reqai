import { RequirementDetailPage } from "@/features/projects/requirement-detail-page";

export default async function RequirementDetailRoute({
  params,
}: {
  params: Promise<{ workspaceId: string; projectId: string; requirementId: string }>;
}) {
  const { workspaceId, projectId, requirementId } = await params;
  return (
    <RequirementDetailPage
      key={`${workspaceId}:${projectId}:${requirementId}`}
      workspaceId={workspaceId}
      projectId={projectId}
      requirementId={requirementId}
    />
  );
}
