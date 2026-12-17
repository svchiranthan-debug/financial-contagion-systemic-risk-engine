import { apiClient } from './client';
import { FailureImpactRequest } from '@/types/impact';
import { SystemicRankingsResponse } from '@/types/ranking';
import { UnifiedScenarioResponse } from '@/types/scenario';

export async function fetchSystemicRankings(
  liquidityShockRatio = '0.0000'
): Promise<SystemicRankingsResponse> {
  const res = await apiClient.get<SystemicRankingsResponse>('/analytics/rankings', {
    params: { liquidity_shock_ratio: liquidityShockRatio },
  });
  return res.data;
}

export async function evaluateFailureImpact(
  payload: FailureImpactRequest
): Promise<UnifiedScenarioResponse> {
  const res = await apiClient.post<UnifiedScenarioResponse>('/analytics/failure-impact', payload);
  return res.data;
}
