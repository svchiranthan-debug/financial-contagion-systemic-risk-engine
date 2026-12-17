export interface CentralitySummary {
  average_pagerank: number;
  max_betweenness: number;
}

export interface TopRankedBank {
  rank: number;
  bank_id: number;
  bank_name: string;
  metric_value: number | string;
  formatted_metric: string;
  context_note: string;
}

export interface SystemOverview {
  total_banks: number;
  total_assets: string;
  total_capital: string;
  total_liabilities: string;
  total_interbank_exposure: string;
  average_capital_ratio: string;
  defaulted_bank_count: number;
  distressed_bank_count: number;
  centrality_summary: CentralitySummary;
  top_banks_by_failure_impact: TopRankedBank[];
  top_banks_by_pagerank: TopRankedBank[];
  top_banks_by_exposure_concentration: TopRankedBank[];
}
