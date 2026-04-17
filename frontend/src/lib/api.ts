import type { RecommendRequest, RecommendResponse } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function getRecommendations(
  req: RecommendRequest
): Promise<RecommendResponse> {
  const res = await fetch(`${API_URL}/api/v1/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });

  if (!res.ok && res.status !== 200) {
    // Backend returns 200 even on GLM failure (graceful degradation);
    // only 4xx/5xx reach here (validation, network).
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/api/v1/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}
