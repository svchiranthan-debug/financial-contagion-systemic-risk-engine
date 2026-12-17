import { describe, it, expect } from 'vitest';
import { apiClient } from '../api/client';

describe('API Client Configuration', () => {
  it('has configured baseURL and headers', () => {
    expect(apiClient.defaults.baseURL).toContain('/api/v1');
    expect(apiClient.defaults.headers['Content-Type']).toBe('application/json');
    expect(apiClient.defaults.timeout).toBe(30000);
  });
});
