import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createWorkspace,
  fetchWorkspaces,
} from "./workspaces";

const originalFetch = global.fetch;

afterEach(() => {
  global.fetch = originalFetch;
  vi.restoreAllMocks();
});

describe("workspace API client", () => {
  it("follows cursor pages and sends the current bearer token", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        items: [{ id: "w-1", name: "Um", role: "OWNER", created_at: "2026-12-05T00:00:00Z" }],
        next_cursor: "cursor-1",
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        items: [{ id: "w-2", name: "Dois", role: "MEMBER", created_at: "2026-12-05T00:00:01Z" }],
        next_cursor: null,
      }), { status: 200 }));
    global.fetch = fetchMock;

    const workspaces = await fetchWorkspaces("access-token");

    expect(workspaces.map((workspace) => workspace.id)).toEqual(["w-1", "w-2"]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][0]).toContain("/v1/workspaces?limit=100");
    const request = fetchMock.mock.calls[0][1] as RequestInit;
    expect((request.headers as Headers).get("Authorization")).toBe("Bearer access-token");
    expect(request.cache).toBe("no-store");
    expect(fetchMock.mock.calls[1][0]).toContain("cursor=cursor-1");
  });

  it("serializes workspace creation requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      id: "w-1",
      name: "Produto",
      role: "OWNER",
      created_at: "2026-12-05T00:00:00Z",
    }), { status: 201 }));
    global.fetch = fetchMock;

    await createWorkspace("access-token", "Produto");

    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: "POST",
      body: JSON.stringify({ name: "Produto" }),
    });
  });

  it("returns safe structured errors for API failures", async () => {
    global.fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      error: { code: "CONFLICT", message: "This user is already a workspace member." },
    }), { status: 409 }));

    await expect(createWorkspace("access-token", "Produto")).rejects.toMatchObject({
      status: 409,
      code: "CONFLICT",
      message: "This user is already a workspace member.",
    });
  });
});
