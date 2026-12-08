"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, KeyRound, Sparkles } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-provider";

type AuthMode = "sign-in" | "sign-up";

export function LoginForm({ mode }: { mode: AuthMode }) {
  const router = useRouter();
  const { status, error: sessionError, isConfigured, signIn, signUp } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (status === "authenticated") router.replace("/workspaces");
  }, [router, status]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");

    try {
      if (mode === "sign-in") {
        await signIn(email.trim(), password);
        router.replace("/workspaces");
      } else {
        const result = await signUp(email.trim(), password, `${window.location.origin}/login`);
        if (result.confirmationRequired) {
          setMessage("Conta criada. Confira seu e-mail para confirmar o cadastro.");
        } else {
          router.replace("/workspaces");
        }
      }
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Não foi possível concluir a autenticação. Tente novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  const signingIn = mode === "sign-in";

  return (
    <main className="grid min-h-screen grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(420px,0.85fr)]">
      <section className="relative hidden overflow-hidden bg-[#17164a] px-12 py-10 text-white lg:flex lg:flex-col lg:justify-between xl:px-20">
        <div className="absolute -right-32 -top-32 size-[28rem] rounded-full border border-white/10" />
        <div className="absolute -bottom-48 -left-40 size-[34rem] rounded-full border border-white/10" />
        <div className="relative flex items-center gap-3 text-sm font-semibold tracking-wide">
          <span className="flex size-10 items-center justify-center rounded-xl bg-white/10 text-indigo-200">
            <Sparkles aria-hidden="true" />
          </span>
          ReqAI
        </div>
        <div className="relative max-w-xl pb-12">
          <p className="mb-5 text-sm font-semibold uppercase tracking-[0.2em] text-indigo-200">
            Engenharia de requisitos
          </p>
          <h1 className="text-5xl font-semibold leading-[1.08] tracking-tight xl:text-6xl">
            Requisitos claros começam com boas perguntas.
          </h1>
          <p className="mt-6 max-w-lg text-lg leading-8 text-indigo-100/80">
            Organize histórias e reveja sugestões com a equipe. A decisão continua sendo humana.
          </p>
        </div>
        <p className="relative text-xs text-indigo-100/60">ReqAI · Projeto acadêmico IFSP</p>
      </section>

      <section className="flex min-h-screen items-center justify-center px-5 py-10 sm:px-8">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 text-sm font-semibold lg:hidden">
            <span className="flex size-10 items-center justify-center rounded-xl bg-indigo-100 text-primary">
              <Sparkles aria-hidden="true" />
            </span>
            ReqAI
          </div>
          <Card className="border-border/80 shadow-lg shadow-indigo-950/5">
            <CardHeader className="gap-3 p-7 pb-5 sm:p-8 sm:pb-6">
              <div className="mb-1 flex size-11 items-center justify-center rounded-xl bg-indigo-50 text-primary">
                <KeyRound aria-hidden="true" />
              </div>
              <CardTitle className="text-2xl tracking-tight">
                {signingIn ? "Acesse sua conta" : "Crie sua conta"}
              </CardTitle>
              <CardDescription className="text-sm leading-6">
                {signingIn
                  ? "Entre para continuar seu trabalho com requisitos no ReqAI."
                  : "Crie sua conta para começar a usar o ReqAI."}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-5 px-7 pb-7 sm:px-8 sm:pb-8">
              {!isConfigured && (
                <Alert>
                  <AlertTitle>Configure o Supabase</AlertTitle>
                  <AlertDescription>
                    Defina a URL e a chave pública em <code>apps/web/.env.local</code> para habilitar login e cadastro.
                  </AlertDescription>
                </Alert>
              )}

              {(error || sessionError) && (
                <Alert variant="destructive">
                  <AlertTitle>Não foi possível concluir</AlertTitle>
                  <AlertDescription>{error || sessionError}</AlertDescription>
                </Alert>
              )}
              {message && (
                <Alert>
                  <AlertTitle>Pronto</AlertTitle>
                  <AlertDescription>{message}</AlertDescription>
                </Alert>
              )}

              {status === "loading" && (
                <p role="status" className="text-sm text-muted-foreground">
                  Validando sua sessão…
                </p>
              )}

              <form className="flex flex-col gap-5" onSubmit={handleSubmit} aria-busy={busy}>
                <FieldGroup>
                  <Field>
                    <FieldLabel htmlFor="email">E-mail</FieldLabel>
                    <Input
                      id="email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      placeholder="voce@exemplo.com"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      required
                      disabled={!isConfigured || busy || status === "loading"}
                    />
                  </Field>
                  <Field>
                    <FieldLabel htmlFor="password">Senha</FieldLabel>
                    <Input
                      id="password"
                      name="password"
                      type="password"
                      autoComplete={signingIn ? "current-password" : "new-password"}
                      placeholder="Sua senha"
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      required
                      disabled={!isConfigured || busy || status === "loading"}
                    />
                    <FieldDescription>A senha é validada pelo Supabase Auth.</FieldDescription>
                  </Field>
                </FieldGroup>
                <Button
                  type="submit"
                  className="w-full"
                  disabled={!isConfigured || busy || status === "loading"}
                >
                  {busy ? "Aguarde…" : signingIn ? "Entrar" : "Criar conta"}
                  {!busy && <ArrowRight aria-hidden="true" data-icon="inline-end" />}
                </Button>
                <p className="text-center text-sm text-muted-foreground">
                  {signingIn ? "Ainda não tem conta?" : "Já tem uma conta?"}{" "}
                  <Link
                    className="rounded font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    href={signingIn ? "/signup" : "/login"}
                  >
                    {signingIn ? "Criar conta" : "Entrar"}
                  </Link>
                </p>
              </form>
            </CardContent>
          </Card>
          <p className="mt-6 px-4 text-center text-xs leading-5 text-muted-foreground">
            Ao usar o ReqAI, não insira informações confidenciais em requisitos enviados para análise externa.
          </p>
        </div>
      </section>
    </main>
  );
}
