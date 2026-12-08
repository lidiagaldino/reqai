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

import { useAuth } from "@/features/auth/auth-provider";
import { fetchWorkspaces, WorkspaceApiError, type Workspace } from "@/lib/api/workspaces";

type WorkspaceContextValue = {
  workspaces: Workspace[];
  selectedWorkspace: Workspace | null;
  selectedWorkspaceId: string | null;
  isLoading: boolean;
  error: string | null;
  refreshWorkspaces: (preferredWorkspaceId?: string) => Promise<Workspace[]>;
  selectWorkspace: (workspaceId: string) => boolean;
};

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { profile, session, signOut } = useAuth();
  const mountedRef = useRef(false);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const applyWorkspaces = useCallback((items: Workspace[], preferredWorkspaceId?: string) => {
    if (!profile) return;
    const storageKey = `reqai:selected-workspace:${profile.id}`;
    let storedId: string | null = null;
    try {
      storedId = window.localStorage.getItem(storageKey);
    } catch {
      // Use the first server-authorized workspace when local storage is unavailable.
    }
    const selected =
      items.find((workspace) => workspace.id === preferredWorkspaceId)
      ?? items.find((workspace) => workspace.id === storedId)
      ?? items[0]
      ?? null;
    setWorkspaces(items);
    setSelectedWorkspaceId(selected?.id ?? null);
    try {
      if (selected) window.localStorage.setItem(storageKey, selected.id);
      else window.localStorage.removeItem(storageKey);
    } catch {
      // Workspace selection remains in memory for this session.
    }
  }, [profile]);

  const refreshWorkspaces = useCallback(async (preferredWorkspaceId?: string) => {
    if (!profile || !session) return [];
    setIsLoading(true);
    setError(null);
    try {
      const items = await fetchWorkspaces(session.access_token);
      if (mountedRef.current) applyWorkspaces(items, preferredWorkspaceId);
      return items;
    } catch (requestError) {
      if (!mountedRef.current) return [];
      if (requestError instanceof WorkspaceApiError && requestError.status === 401) {
        void signOut().catch(() => undefined);
      }
      setWorkspaces([]);
      setSelectedWorkspaceId(null);
      setError("Não foi possível carregar seus workspaces. Tente novamente.");
      return [];
    } finally {
      if (mountedRef.current) setIsLoading(false);
    }
  }, [applyWorkspaces, profile, session, signOut]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    if (!profile || !session) return;
    let active = true;
    void fetchWorkspaces(session.access_token)
      .then((items) => {
        if (!active) return;
        applyWorkspaces(items);
        setError(null);
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        if (requestError instanceof WorkspaceApiError && requestError.status === 401) {
          void signOut().catch(() => undefined);
        }
        setWorkspaces([]);
        setSelectedWorkspaceId(null);
        setError("Não foi possível carregar seus workspaces. Tente novamente.");
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [applyWorkspaces, profile, session, signOut]);

  const selectWorkspace = useCallback((workspaceId: string) => {
    const workspace = workspaces.find((item) => item.id === workspaceId);
    if (!workspace || !profile) return false;
    setSelectedWorkspaceId(workspaceId);
    try {
      window.localStorage.setItem(`reqai:selected-workspace:${profile.id}`, workspaceId);
    } catch {
      // Selection remains active for this tab even when browser storage is unavailable.
    }
    return true;
  }, [profile, workspaces]);

  const value = useMemo<WorkspaceContextValue>(() => ({
    workspaces,
    selectedWorkspace: workspaces.find((item) => item.id === selectedWorkspaceId) ?? null,
    selectedWorkspaceId,
    isLoading,
    error,
    refreshWorkspaces,
    selectWorkspace,
  }), [workspaces, selectedWorkspaceId, isLoading, error, refreshWorkspaces, selectWorkspace]);

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspaces(): WorkspaceContextValue {
  const value = useContext(WorkspaceContext);
  if (!value) throw new Error("useWorkspaces must be used within WorkspaceProvider.");
  return value;
}
