import { apiClient } from './client';
import {
  MultiScenarioComparisonResponse,
  ScenarioRunRequest,
  ScenarioTimelineResponse,
  UnifiedScenarioResponse,
} from '@/types/scenario';

export async function runScenario(payload: ScenarioRunRequest): Promise<UnifiedScenarioResponse> {
  const res = await apiClient.post<UnifiedScenarioResponse>('/scenarios/run', payload);
  return res.data;
}

export async function compareScenarios(
  scenarios: ScenarioRunRequest[]
): Promise<MultiScenarioComparisonResponse> {
  const res = await apiClient.post<MultiScenarioComparisonResponse>('/scenarios/compare', {
    scenarios,
  });
  return res.data;
}

export async function fetchScenarioTimeline(
  payload: ScenarioRunRequest
): Promise<ScenarioTimelineResponse> {
  const res = await apiClient.post<ScenarioTimelineResponse>('/scenarios/timeline', payload);
  return res.data;
}
