"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/features/auth/auth-provider";

export function AuthGuard({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { status, error, retrySession } = useAuth();

  useEffect(() => {
    if (status === "unauthenticated") router.replace("/login");
  }, [router, status]);

  if (status === "authenticated") return children;

  if (status === "error") {
    return (
      <main className="mx-auto flex min-h-screen max-w-xl items-center px-5 py-10">
        <div className="w-full space-y-4">
          <Alert variant="destructive">
            <AlertTitle>Não foi possível validar sua sessão</AlertTitle>
            <AlertDescription>{error ?? "Tente novamente."}</AlertDescription>
          </Alert>
          <Button type="button" onClick={() => void retrySession()}>
            Tentar novamente
          </Button>
        </div>
      </main>
    );
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-5" aria-busy="true">
      <p role="status" className="text-sm text-muted-foreground">
        Validando sua sessão…
      </p>
    </main>
  );
}
