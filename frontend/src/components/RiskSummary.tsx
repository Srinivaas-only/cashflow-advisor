import type { CashRiskSummary } from "@/lib/types";
import { AlertTriangle, CheckCircle, AlertCircle } from "lucide-react";

const riskConfig = {
  low: {
    label: "Healthy",
    bg: "bg-emerald-50 border-emerald-200",
    text: "text-emerald-900",
    Icon: CheckCircle,
    iconClass: "text-emerald-600",
  },
  medium: {
    label: "Watch",
    bg: "bg-amber-50 border-amber-200",
    text: "text-amber-900",
    Icon: AlertCircle,
    iconClass: "text-amber-600",
  },
  high: {
    label: "Critical",
    bg: "bg-red-50 border-red-200",
    text: "text-red-900",
    Icon: AlertTriangle,
    iconClass: "text-red-600",
  },
} as const;

export default function RiskSummary({ summary }: { summary: CashRiskSummary }) {
  const cfg = riskConfig[summary.risk_level];
  const Icon = cfg.Icon;

  return (
    <div className={`rounded-lg border p-5 ${cfg.bg} ${cfg.text}`}>
      <div className="flex items-start gap-3">
        <Icon className={`mt-0.5 flex-shrink-0 ${cfg.iconClass}`} size={24} />
        <div className="flex-1">
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="text-lg font-bold">
              Cash flow: {cfg.label.toUpperCase()}
            </h2>
            {summary.days_until_crunch !== null && (
              <span className="text-sm font-medium">
                {summary.days_until_crunch} days until crunch
              </span>
            )}
          </div>
          <p className="mt-1 text-sm">
            Projected shortfall:{" "}
            <span className="font-bold">
              RM{summary.projected_shortfall_rm.toFixed(0)}
            </span>
          </p>
          {summary.key_drivers.length > 0 && (
            <ul className="mt-3 list-inside list-disc space-y-0.5 text-sm">
              {summary.key_drivers.map((driver, i) => (
                <li key={i}>{driver}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
