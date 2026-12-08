import { ProjectDetailPage } from "@/features/projects/project-detail-page";

export default async function ProjectDetailRoute({
  params,
}: {
  params: Promise<{ workspaceId: string; projectId: string }>;
}) {
  const { workspaceId, projectId } = await params;
  return (
    <ProjectDetailPage
      key={`${workspaceId}:${projectId}`}
      workspaceId={workspaceId}
      projectId={projectId}
    />
  );
}
