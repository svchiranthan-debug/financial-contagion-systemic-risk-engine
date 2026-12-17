export interface FailureImpactRequest {
  bank_id: number;
  liquidity_shock_ratio?: string;
  recovery_rate_override?: string | null;
}
