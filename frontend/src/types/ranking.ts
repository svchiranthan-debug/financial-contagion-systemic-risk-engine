export interface RankedBankItem {
  rank: number;
  bank_id: number;
  bank_name: string;
  metric_value: number | string;
  formatted_metric: string;
  context_note: string;
}

export interface SystemicRankingsResponse {
  centrality_ranking: RankedBankItem[];
  concentration_ranking: RankedBankItem[];
  failure_impact_ranking: RankedBankItem[];
}
