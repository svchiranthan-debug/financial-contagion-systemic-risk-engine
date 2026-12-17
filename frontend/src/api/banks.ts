import { apiClient } from './client';
import { Bank, BankSystemicProfile } from '@/types/bank';

export async function fetchBanks(): Promise<Bank[]> {
  const res = await apiClient.get<Bank[]>('/banks');
  return res.data;
}

export async function fetchBankProfile(
  bankId: number,
  liquidityShockRatio = '0.0000'
): Promise<BankSystemicProfile> {
  const res = await apiClient.get<BankSystemicProfile>(`/analytics/banks/${bankId}`, {
    params: { liquidity_shock_ratio: liquidityShockRatio },
  });
  return res.data;
}
