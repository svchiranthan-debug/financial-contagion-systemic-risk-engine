export interface ScenarioRunRequest {
  initial_default_bank_ids: number[];
  scenario_name?: string;
  description?: string;
  capital_ratio_threshold?: string;
  recovery_rate_override?: string | null;
  liquidity_shock_ratio?: string;
  market_impact_multiplier?: string;
  capital_buffer_ratio?: string;
}

export interface UnifiedScenarioConfig {
  scenario_name: string;
  initial_default_bank_ids: number[];
  capital_ratio_threshold: string;
  recovery_rate_override: string | null;
  liquidity_shock_ratio: string;
  capital_buffer_ratio?: string;
  market_impact_coefficient: string;
  maximum_price_impact: string;
  liquidation_priority: string[];
}

export interface UnifiedSystemSummary {
  total_banks: number;
  defaulted_banks: number;
  distressed_banks: number;
  affected_banks: number;
  propagation_rounds: number;
  total_capital_loss: string;
  total_credit_loss: string;
  total_liquidity_shortfall: string;
  total_forced_sale_value: string;
  total_realized_loss: string;
  total_mark_to_market_loss: string;
  debtrank_score: string;
}

export interface UnifiedBankSummary {
  bank_id: number;
  bank_name: string;
  initial_capital: string;
  final_capital: string;
  initial_capital_ratio: string;
  final_capital_ratio: string;
  credit_loss: string;
  realized_loss: string;
  mark_to_market_loss: string;
  liquidity_shortfall: string;
  forced_sale_value: string;
  final_status: 'ACTIVE' | 'DISTRESSED' | 'DEFAULTED';
  default_cause: string;
}

export interface TimelineEvent {
  sequence_number: number;
  propagation_round: number;
  event_type: string;
  affected_bank_id: number;
  affected_bank_name: string;
  source_bank_id: number | null;
  source_bank_name: string | null;
  asset_type: string | null;
  loss_amount: string;
  sale_amount: string;
  realized_loss: string;
  mtm_loss: string;
  price_before: string | null;
  price_after: string | null;
  capital_before: string;
  capital_after: string;
  capital_ratio_after: string;
  resulting_status: string;
  default_cause: string;
  reason: string;
}

export interface UnifiedScenarioResponse {
  scenario: UnifiedScenarioConfig;
  system_summary: UnifiedSystemSummary;
  bank_summaries: UnifiedBankSummary[];
  timeline: TimelineEvent[];
}

export interface ScenarioComparisonItem {
  scenario_name: string;
  initial_default_bank_ids: number[];
  liquidity_shock_ratio: string;
  capital_buffer_ratio?: string;
  default_count: number;
  distressed_count: number;
  affected_count: number;
  propagation_rounds: number;
  total_capital_loss: string;
  credit_loss: string;
  liquidity_shortfall: string;
  forced_sale_value: string;
  realized_loss: string;
  mtm_loss: string;
  debtrank_score: string;
}

export interface MultiScenarioComparisonResponse {
  comparisons: ScenarioComparisonItem[];
}

export interface ScenarioTimelineResponse {
  scenario_name: string;
  total_events: number;
  events: TimelineEvent[];
}
