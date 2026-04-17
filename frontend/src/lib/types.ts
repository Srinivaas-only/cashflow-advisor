// Types mirror backend/app/models/schemas.py
// Keep these in sync manually for the hackathon scope.
// (Alternatively: generate from OpenAPI at /openapi.json)

export type Priority = "high" | "medium" | "low";
export type RiskLevel = "low" | "medium" | "high";

export interface Invoice {
  id: string;
  client: string;
  amount_rm: number;
  issued: string;
  due: string;
  status: string;
}

export interface Expense {
  id: string;
  item: string;
  amount_rm: number;
  due: string;
}

export interface ClientMessage {
  client: string;
  date: string;
  text: string;
}

export interface RecommendRequest {
  invoices: Invoice[];
  expenses_upcoming: Expense[];
  messages: ClientMessage[];
}

export interface Recommendation {
  id: string;
  action: string;
  target: string;
  priority: Priority;
  impact_rm: number;
  confidence: number;
  reasoning: string;
  data_points_used: string[];
}

export interface CashRiskSummary {
  risk_level: RiskLevel;
  projected_shortfall_rm: number;
  days_until_crunch: number | null;
  key_drivers: string[];
}

export interface RecommendResponse {
  ok: boolean;
  recommendations: Recommendation[];
  cash_risk_summary: CashRiskSummary | null;
  assumptions: string[];
  model?: string | null;
  cached?: boolean;
  error?: string | null;
}
