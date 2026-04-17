import type { Recommendation } from "@/lib/types";
import { ArrowRight } from "lucide-react";

const priorityStyles: Record<string, string> = {
  high: "bg-red-100 text-red-800 border-red-200",
  medium: "bg-amber-100 text-amber-800 border-amber-200",
  low: "bg-slate-100 text-slate-700 border-slate-200",
};

export default function RecommendationCard({ rec }: { rec: Recommendation }) {
  const priorityClass = priorityStyles[rec.priority] ?? priorityStyles.low;
  const confidencePct = Math.round(rec.confidence * 100);

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1">
          <div className="mb-2 flex items-center gap-2">
            <span
              className={`inline-block rounded-full border px-2 py-0.5 text-xs font-semibold uppercase ${priorityClass}`}
            >
              {rec.priority}
            </span>
            <span className="text-xs text-slate-500">
              Confidence: {confidencePct}%
            </span>
          </div>
          <h3 className="text-base font-semibold text-slate-900">
            {rec.action}
          </h3>
          <div className="mt-1 flex items-center gap-1 text-sm text-slate-600">
            <ArrowRight size={14} />
            <span>{rec.target}</span>
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs text-slate-500">Impact</div>
          <div
            className={`text-lg font-bold ${
              rec.impact_rm >= 0 ? "text-emerald-600" : "text-red-600"
            }`}
          >
            {rec.impact_rm >= 0 ? "+" : ""}
            RM{Math.abs(rec.impact_rm).toFixed(0)}
          </div>
        </div>
      </div>

      <p className="mt-3 text-sm leading-relaxed text-slate-700">
        <span className="font-medium text-slate-900">Reasoning: </span>
        {rec.reasoning}
      </p>

      {rec.data_points_used.length > 0 && (
        <div className="mt-3 border-t border-slate-100 pt-3">
          <div className="mb-1 text-xs font-medium text-slate-500">
            Based on:
          </div>
          <div className="flex flex-wrap gap-1">
            {rec.data_points_used.map((dp, i) => (
              <code
                key={i}
                className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-700"
              >
                {dp}
              </code>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
