"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import type { Session, SupabaseClient } from "@supabase/supabase-js";

import { fetchProfile, ProfileRequestError, type Profile } from "@/lib/api/profile";
import { createSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase/browser";

export type AuthStatus = "loading" | "unauthenticated" | "authenticated" | "error";

type SignUpResult = { confirmationRequired: boolean };

type AuthContextValue = {
  session: Session | null;
  profile: Profile | null;
  status: AuthStatus;
  error: string | null;
  isConfigured: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string, redirectTo: string) => Promise<SignUpResult>;
  signOut: () => Promise<void>;
  retrySession: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const clientRef = useRef<SupabaseClient | null>(null);
  const mountedRef = useRef(false);
  const invalidSessionRef = useRef(false);
  const validationIdRef = useRef(0);
  const activeValidationRef = useRef<{ token: string; promise: Promise<void> } | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [status, setStatus] = useState<AuthStatus>(
    isSupabaseConfigured ? "loading" : "unauthenticated",
  );
  const [error, setError] = useState<string | null>(null);

  const validateSession = useCallback(async (nextSession: Session | null) => {
    const activeValidation = activeValidationRef.current;
    if (nextSession && activeValidation?.token === nextSession.access_token) {
      setSession(nextSession);
      await activeValidation.promise;
      return;
    }
    if (!nextSession) activeValidationRef.current = null;

    validationIdRef.current += 1;
    const validationId = validationIdRef.current;
    setSession(nextSession);
    setProfile(null);

    if (!nextSession) {
      setStatus("unauthenticated");
      setError(
        invalidSessionRef.current
          ? "Sua sessão expirou. Entre novamente para continuar."
          : null,
      );
      return;
    }

    invalidSessionRef.current = false;
    setError(null);
    const token = nextSession.access_token;
    setStatus("loading");
    const promise = (async () => {
      try {
        const verifiedProfile = await fetchProfile(token);
        if (!mountedRef.current || validationIdRef.current !== validationId) return;
        setProfile(verifiedProfile);
        setStatus("authenticated");
      } catch (requestError) {
        if (!mountedRef.current || validationIdRef.current !== validationId) return;
        setProfile(null);
        if (requestError instanceof ProfileRequestError && requestError.status === 401) {
          invalidSessionRef.current = true;
          setSession(null);
          setStatus("unauthenticated");
          setError("Sua sessão expirou. Entre novamente para continuar.");
          void clientRef.current?.auth.signOut({ scope: "local" }).catch(() => undefined);
          return;
        }
        setStatus("error");
        setError("Não foi possível validar sua sessão com a API. Verifique a conexão e tente novamente.");
      }
    })();
    activeValidationRef.current = { token, promise };
    try {
      await promise;
    } finally {
      if (activeValidationRef.current?.promise === promise) {
        activeValidationRef.current = null;
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    if (!isSupabaseConfigured) {
      return () => {
        mountedRef.current = false;
      };
    }

    const client = createSupabaseBrowserClient();
    clientRef.current = client;
    const {
      data: { subscription },
    } = client.auth.onAuthStateChange((_event, nextSession) => {
      queueMicrotask(() => {
        if (mountedRef.current) void validateSession(nextSession);
      });
    });

    void client.auth.getSession().then(({ data, error: sessionError }) => {
      if (!mountedRef.current) return;
      if (sessionError) {
        setStatus("error");
        setError("Não foi possível recuperar a sessão salva. Tente novamente.");
        return;
      }
      void validateSession(data.session);
    }).catch(() => {
      if (!mountedRef.current) return;
      setStatus("error");
      setError("Não foi possível recuperar a sessão salva. Tente novamente.");
    });

    return () => {
      mountedRef.current = false;
      subscription.unsubscribe();
      clientRef.current = null;
    };
  }, [validateSession]);

  const signIn = useCallback(async (email: string, password: string) => {
    const client = clientRef.current;
    if (!client) throw new Error("Configure o Supabase para habilitar a autenticação.");
    try {
      const { data, error: authError } = await client.auth.signInWithPassword({ email, password });
      if (authError || !data.session) throw new Error();
      // Let the page navigate after Supabase accepts the credentials. AuthGuard keeps
      // protected content hidden until the API verifies this token through /v1/me.
      void validateSession(data.session);
    } catch {
      throw new Error("Não foi possível entrar. Confira o e-mail e a senha e tente novamente.");
    }
  }, [validateSession]);

  const signUp = useCallback(async (email: string, password: string, redirectTo: string) => {
    const client = clientRef.current;
    if (!client) throw new Error("Configure o Supabase para habilitar a autenticação.");
    try {
      const { data, error: authError } = await client.auth.signUp({
        email,
        password,
        options: { emailRedirectTo: redirectTo },
      });
      if (authError) throw new Error();
      if (data.session) await validateSession(data.session);
      return { confirmationRequired: !data.session };
    } catch {
      throw new Error("Não foi possível criar a conta. Confira os dados e tente novamente.");
    }
  }, [validateSession]);

  const signOut = useCallback(async () => {
    const client = clientRef.current;
    if (!client) return;
    try {
      const { error: authError } = await client.auth.signOut({ scope: "local" });
      if (authError) throw new Error();
      await validateSession(null);
    } catch {
      throw new Error("Não foi possível encerrar a sessão. Tente novamente.");
    }
  }, [validateSession]);

  const retrySession = useCallback(async () => {
    const client = clientRef.current;
    if (!client) {
      setStatus("unauthenticated");
      return;
    }
    setStatus("loading");
    setError(null);
    try {
      const { data, error: sessionError } = await client.auth.getSession();
      if (sessionError) throw sessionError;
      await validateSession(data.session);
    } catch {
      setStatus("error");
      setError("Não foi possível recuperar a sessão salva. Tente novamente.");
    }
  }, [validateSession]);

  const value = useMemo<AuthContextValue>(() => ({
    session,
    profile,
    status,
    error,
    isConfigured: isSupabaseConfigured,
    signIn,
    signUp,
    signOut,
    retrySession,
  }), [session, profile, status, error, signIn, signUp, signOut, retrySession]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AuthProvider.");
  return value;
}
