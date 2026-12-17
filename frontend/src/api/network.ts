import { apiClient } from './client';
import { NetworkGraphResponse } from '@/types/network';

export async function fetchNetworkGraph(): Promise<NetworkGraphResponse> {
  const res = await apiClient.get<NetworkGraphResponse>('/analytics/network');
  return res.data;
}
