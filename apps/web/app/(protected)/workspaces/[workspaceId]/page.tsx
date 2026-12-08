import { WorkspaceDetailPage } from "@/features/workspaces/workspace-detail-page";

export default async function WorkspaceRoute({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const { workspaceId } = await params;
  return <WorkspaceDetailPage key={workspaceId} workspaceId={workspaceId} />;
}
