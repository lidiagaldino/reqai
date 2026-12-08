export type Profile = { id: string; email: string; created_at: string };

export class ProfileRequestError extends Error {
  constructor(readonly status: number) {
    super("Profile request failed.");
    this.name = "ProfileRequestError";
  }
}

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function fetchProfile(accessToken: string): Promise<Profile> {
  const response = await fetch(`${apiBaseUrl.replace(/\/$/, "")}/v1/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
  if (!response.ok) {
    throw new ProfileRequestError(response.status);
  }
  return (await response.json()) as Profile;
}

