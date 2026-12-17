import { apiClient } from './client';
import { SystemOverview } from '@/types/overview';

export async function fetchSystemOverview(): Promise<SystemOverview> {
  const res = await apiClient.get<SystemOverview>('/overview');
  return res.data;
}
