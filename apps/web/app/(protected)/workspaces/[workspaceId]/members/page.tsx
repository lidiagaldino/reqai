import { WorkspaceMembersPage } from "@/features/workspaces/workspace-members-page";

export default async function WorkspaceMembersRoute({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const { workspaceId } = await params;
  return <WorkspaceMembersPage key={workspaceId} workspaceId={workspaceId} />;
}
