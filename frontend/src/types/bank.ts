export type BankStatus = 'ACTIVE' | 'DISTRESSED' | 'DEFAULTED';

export interface Bank {
  id: number;
  name: string;
  capital: string;
  total_assets: string;
  total_liabilities: string;
  cash: string;
  risk_weighted_assets: string;
  status: BankStatus;
  created_at?: string;
  updated_at?: string;
}

export interface NetworkCentrality {
  bank_id: number;
  bank_name: string;
  in_degree: number;
  out_degree: number;
  weighted_in_degree: string;
  weighted_out_degree: string;
  pagerank: number;
  betweenness_centrality: number;
}

export interface ExposureConcentration {
  bank_id: number;
  bank_name: string;
  total_outgoing_exposure: string;
  total_incoming_exposure: string;
  largest_counterparty_exposure: string;
  largest_counterparty_id: number | null;
  largest_counterparty_name: string | null;
  largest_exposure_to_capital: string;
  largest_exposure_to_assets: string;
  outgoing_exposure_to_capital: string;
  incoming_exposure_to_capital: string;
}

export interface BankFailureImpactSummary {
  trigger_bank_id: number;
  trigger_bank_name: string;
  liquidity_shock_ratio: string;
  additional_defaults: number;
  distressed_count: number;
  affected_bank_count: number;
  total_capital_loss_caused: string;
  credit_loss_caused: string;
  realized_loss_caused: string;
  mtm_loss_caused: string;
  forced_sales_caused: string;
  propagation_depth: number;
  debtrank_score: string;
  credit_contribution_pct: string;
  liquidity_contribution_pct: string;
  defaulted_bank_ids: number[];
  distressed_bank_ids: number[];
}

export interface BankSystemicProfile {
  bank_id: number;
  bank_name: string;
  capital: string;
  capital_ratio: string;
  total_assets: string;
  total_liabilities: string;
  centrality: NetworkCentrality;
  concentration: ExposureConcentration;
  failure_impact: BankFailureImpactSummary;
}
