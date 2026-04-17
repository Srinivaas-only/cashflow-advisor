"use client";

import { useState } from "react";
import RecommendationCard from "@/components/RecommendationCard";
import RiskSummary from "@/components/RiskSummary";
import { getRecommendations } from "@/lib/api";
import type { RecommendRequest, RecommendResponse } from "@/lib/types";
import { Sparkles, Loader2 } from "lucide-react";

// Demo scenarios hard-coded here so the pitch video can trigger each
// with one click. In production these would come from user upload.
const SCENARIOS: Record<string, RecommendRequest> = {
  moderate: {
    invoices: [
      {
        id: "INV-001",
        client: "Alpha Studio",
        amount_rm: 2400,
        issued: "2026-03-15",
        due: "2026-03-30",
        status: "overdue_17d",
      },
      {
        id: "INV-002",
        client: "Beta Cafe",
        amount_rm: 850,
        issued: "2026-04-01",
        due: "2026-04-15",
        status: "due_in_2d",
      },
    ],
    expenses_upcoming: [
      {
        id: "EXP-05",
        item: "Adobe CC subscription",
        amount_rm: 280,
        due: "2026-04-20",
      },
      {
        id: "EXP-06",
        item: "Office rent (shared)",
        amount_rm: 650,
        due: "2026-04-30",
      },
    ],
    messages: [
      {
        client: "Alpha Studio",
        date: "2026-04-10",
        text: "Bro sorry, cashflow tight this month. Can extend another 2 weeks?",
      },
    ],
  },
};

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [resp, setResp] = useState<RecommendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function runScenario(key: string) {
    setLoading(true);
    setError(null);
    setResp(null);
    try {
      const result = await getRecommendations(SCENARIOS[key]);
      setResp(result);
      if (!result.ok) {
        setError(result.error || "Unknown model error");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Network error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="mb-10">
        <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-slate-900 px-3 py-1 text-xs font-medium text-white">
          <Sparkles size={14} />
          <span>Powered by Z.AI GLM</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Cash Flow Advisor
        </h1>
        <p className="mt-2 text-lg text-slate-600">
          Decision intelligence for Malaysian micro-SMEs. Upload your invoices
          and client messages — get ranked recommendations with reasoning.
        </p>
      </header>

      <section className="mb-8">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Demo scenarios
        </h2>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => runScenario("moderate")}
            disabled={loading}
            className="rounded-lg bg-brand px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <Loader2 className="animate-spin" size={16} />
                Analysing...
              </span>
            ) : (
              "Run: Moderate stress scenario"
            )}
          </button>
        </div>
      </section>

      {error && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <strong>Error: </strong> {error}
          <p className="mt-1 text-xs">
            Check that the backend is running on{" "}
            <code className="rounded bg-red-100 px-1">
              {process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}
            </code>
            .
          </p>
        </div>
      )}

      {resp?.ok && resp.cash_risk_summary && (
        <div className="mb-6">
          <RiskSummary summary={resp.cash_risk_summary} />
        </div>
      )}

      {resp?.ok && resp.recommendations.length > 0 && (
        <section>
          <h2 className="mb-4 text-lg font-semibold text-slate-900">
            Recommended actions
          </h2>
          <div className="space-y-3">
            {resp.recommendations.map((rec) => (
              <RecommendationCard key={rec.id} rec={rec} />
            ))}
          </div>
        </section>
      )}

      {resp?.ok && resp.assumptions.length > 0 && (
        <section className="mt-8 rounded-lg bg-slate-100 p-4">
          <h3 className="mb-2 text-sm font-semibold text-slate-700">
            Assumptions made
          </h3>
          <ul className="list-inside list-disc space-y-0.5 text-sm text-slate-600">
            {resp.assumptions.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ul>
        </section>
      )}

      {resp && (
        <footer className="mt-10 border-t border-slate-200 pt-4 text-xs text-slate-500">
          Model: {resp.model ?? "unknown"} {resp.cached && "· cached"}
        </footer>
      )}
    </main>
  );
}
