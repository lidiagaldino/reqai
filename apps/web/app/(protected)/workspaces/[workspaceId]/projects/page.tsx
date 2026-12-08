import { ProjectListPage } from "@/features/projects/project-list-page";

export default async function ProjectsRoute({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const { workspaceId } = await params;
  return <ProjectListPage key={workspaceId} workspaceId={workspaceId} />;
}
