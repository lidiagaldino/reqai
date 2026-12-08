import type { ReactNode } from "react";

import { AuthGuard } from "@/features/auth/auth-guard";
import { AppShell } from "@/features/layout/app-shell";
import { WorkspaceProvider } from "@/features/workspaces/workspace-provider";

export default function ProtectedLayout({ children }: { children: ReactNode }) {
  return (
    <AuthGuard>
      <WorkspaceProvider>
        <AppShell>{children}</AppShell>
      </WorkspaceProvider>
    </AuthGuard>
  );
}
