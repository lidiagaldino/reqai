import type { Analysis } from "@/lib/api/analyses";

export type IssueChange = {
  status: "PERSISTENT" | "NOT_REAPPEARED" | "NEW";
  issue: NonNullable<Analysis["result"]>["issues"][number];
};

function normalize(value: string): string {
  return value
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLocaleLowerCase("pt-BR")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .replace(/\s+/g, " ");
}

function fingerprint(issue: NonNullable<Analysis["result"]>["issues"][number]): string {
  const evidence = issue.evidence
    .map((item) => `${item.source}:${normalize(item.quote)}`)
    .sort()
    .join("|");
  const detail = issue.missing_information?.trim()
    ? `missing:${normalize(issue.missing_information)}`
    : evidence || `description:${normalize(issue.description)}`;
  return `${issue.type}|${detail}`;
}

export function compareAnalysisIssues(
  previous: Analysis,
  current: Analysis,
): IssueChange[] {
  const currentByFingerprint = new Map<string, NonNullable<Analysis["result"]>["issues"]>();
  for (const issue of current.result?.issues ?? []) {
    const key = fingerprint(issue);
    currentByFingerprint.set(key, [...(currentByFingerprint.get(key) ?? []), issue]);
  }

  const changes: IssueChange[] = [];
  for (const issue of previous.result?.issues ?? []) {
    const key = fingerprint(issue);
    const matches = currentByFingerprint.get(key) ?? [];
    if (matches.length) {
      changes.push({ status: "PERSISTENT", issue: matches.shift()! });
      currentByFingerprint.set(key, matches);
    } else {
      changes.push({ status: "NOT_REAPPEARED", issue });
    }
  }
  for (const matches of currentByFingerprint.values()) {
    for (const issue of matches) changes.push({ status: "NEW", issue });
  }
  return changes;
}
