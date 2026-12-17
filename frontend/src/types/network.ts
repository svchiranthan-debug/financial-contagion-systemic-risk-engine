export interface NetworkGraphSummary {
  node_count: number;
  edge_count: number;
  total_exposure: string;
  average_exposure: string;
  maximum_exposure: string;
}

export interface NetworkNode {
  bank_id: number;
  bank_name: string;
  capital: string;
  capital_ratio: string;
  status: 'ACTIVE' | 'DISTRESSED' | 'DEFAULTED';
  page_rank: number;
  betweenness: number;
  weighted_in_degree: string;
  weighted_out_degree: string;
}

export interface NetworkEdge {
  source_bank_id: number;
  source_bank_name: string;
  target_bank_id: number;
  target_bank_name: string;
  exposure_amount: string;
  recovery_rate: string;
}

export interface NetworkGraphResponse {
  summary: NetworkGraphSummary;
  nodes: NetworkNode[];
  edges: NetworkEdge[];
}
