export type Page<T> = { items: T[]; next_cursor: string | null };

type ApiErrorPayload = { error?: { code?: string; message?: string } };

export class ApiRequestError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function apiRequest<T>(
  path: string,
  accessToken: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${accessToken}`);
  if (init.body) headers.set("Content-Type", "application/json");

  const response = await fetch(`${apiBaseUrl.replace(/\/$/, "")}/v1${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (response.status === 204) return undefined as T;

  const payload = (await response.json().catch(() => null)) as ApiErrorPayload | T | null;
  if (!response.ok) {
    const details = payload as ApiErrorPayload | null;
    throw new ApiRequestError(
      response.status,
      details?.error?.code ?? "REQUEST_FAILED",
      details?.error?.message ?? "A operação não pôde ser concluída.",
    );
  }
  if (payload === null) throw new Error("A API retornou uma resposta inválida.");
  return payload as T;
}

export async function apiRequestAllPages<T>(
  path: string,
  accessToken: string,
): Promise<T[]> {
  const items: T[] = [];
  const seenCursors = new Set<string>();
  let cursor: string | null = null;
  do {
    const query = new URLSearchParams({ limit: "100" });
    if (cursor) query.set("cursor", cursor);
    const page = await apiRequest<Page<T>>(`${path}?${query}`, accessToken);
    items.push(...page.items);
    cursor = page.next_cursor;
    if (cursor && seenCursors.has(cursor)) {
      throw new Error("A paginação da API não avançou.");
    }
    if (cursor) seenCursors.add(cursor);
  } while (cursor);
  return items;
}
