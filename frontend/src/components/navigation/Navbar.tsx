import React, { useEffect, useState } from 'react';
import { Database, RefreshCw, Menu, X, Landmark } from 'lucide-react';
import { apiClient } from '@/api/client';

interface NavbarProps {
  onRefreshAll?: () => void;
  isRefreshing?: boolean;
  isMobileMenuOpen?: boolean;
  onToggleMobileMenu?: () => void;
  currentScenarioName?: string;
  systemStatus?: 'HEALTHY' | 'DISTRESSED' | 'CRITICAL';
}

export const Navbar: React.FC<NavbarProps> = ({
  onRefreshAll,
  isRefreshing = false,
  isMobileMenuOpen = false,
  onToggleMobileMenu,
  currentScenarioName = 'Bank E Default (20% Shock)',
  systemStatus = 'CRITICAL',
}) => {
  const [currentTime, setCurrentTime] = useState<string>('');
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    const updateTimer = () => {
      const now = new Date();
      setCurrentTime(
        now.toLocaleTimeString('en-US', {
          hour12: false,
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        }) + ' UTC'
      );
    };
    updateTimer();
    const timer = setInterval(updateTimer, 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        await apiClient.get('/health', { baseURL: '' });
        setBackendHealthy(true);
      } catch {
        setBackendHealthy(false);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="h-14 border-b border-slate-200 bg-white px-4 sm:px-6 flex items-center justify-between sticky top-0 z-40 shadow-xs">
      {/* Brand Title & Mobile Toggle */}
      <div className="flex items-center gap-3">
        {onToggleMobileMenu && (
          <button
            onClick={onToggleMobileMenu}
            aria-label={isMobileMenuOpen ? 'Close Navigation Menu' : 'Open Navigation Menu'}
            aria-expanded={isMobileMenuOpen}
            className="md:hidden p-1.5 rounded text-slate-500 hover:text-slate-900 hover:bg-slate-100 transition-colors border border-slate-200"
          >
            {isMobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        )}

        <div className="p-1.5 rounded bg-slate-900 text-white">
          <Landmark className="w-4 h-4" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xs sm:text-sm font-bold text-slate-900 tracking-wider uppercase truncate max-w-[220px] sm:max-w-none">
              SYSTEMIC RISK OBSERVATORY
            </h1>
            <span className="hidden sm:inline-block px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-100 text-slate-700 border border-slate-300 num-mono">
              v1.0-MACRO
            </span>
          </div>
          <p className="hidden sm:block text-[10px] text-slate-500 font-medium">
            Interactive Financial Network Stress-Testing Platform
          </p>
        </div>
      </div>

      {/* Center Scenario Pill (Desktop) */}
      <div className="hidden lg:flex items-center gap-2 px-3 py-1 rounded bg-slate-50 border border-slate-200 text-xs">
        <span className="text-[10px] uppercase font-mono font-bold text-slate-500">
          ACTIVE SCENARIO:
        </span>
        <span className="font-bold text-slate-800 truncate max-w-xs font-mono text-[11px]">
          {currentScenarioName}
        </span>
        <span
          className={`px-1.5 py-0.2 rounded text-[10px] font-bold border ${
            systemStatus === 'CRITICAL'
              ? 'bg-rose-50 text-rose-700 border-rose-200'
              : systemStatus === 'DISTRESSED'
              ? 'bg-amber-50 text-amber-700 border-amber-200'
              : 'bg-emerald-50 text-emerald-700 border-emerald-200'
          }`}
        >
          {systemStatus}
        </span>
      </div>

      {/* Right Controls & Heartbeat */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Reset / Refresh Scenario */}
        {onRefreshAll && (
          <button
            onClick={onRefreshAll}
            disabled={isRefreshing}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-bold bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 transition-colors shadow-xs"
            title="Reset Scenario to Baseline"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin' : ''}`} />
            <span className="hidden sm:inline">Reset</span>
          </button>
        )}

        {/* Backend Heartbeat */}
        <div className="flex items-center gap-2 px-2.5 py-1 rounded bg-slate-50 border border-slate-200 text-xs">
          <Database className="w-3.5 h-3.5 text-slate-500" />
          <span className="hidden sm:inline text-slate-500 font-medium">API:</span>
          {backendHealthy === true && (
            <span className="inline-flex items-center text-emerald-700 font-semibold gap-1 text-[11px]">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
              ONLINE
            </span>
          )}
          {backendHealthy === false && (
            <span className="inline-flex items-center text-rose-700 font-semibold gap-1 text-[11px]">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-600" />
              OFFLINE
            </span>
          )}
          {backendHealthy === null && (
            <span className="text-slate-500 text-[11px]">CHECKING...</span>
          )}
        </div>

        {/* Standard Currency Badge */}
        <div className="hidden xl:inline-block px-2.5 py-1 rounded bg-slate-50 border border-slate-200 text-[11px] font-mono font-bold text-slate-700">
          UNIT: ₹ Cr
        </div>

        {/* Live Clock */}
        <div className="hidden sm:flex items-center px-2.5 py-1 rounded bg-slate-100 border border-slate-200 text-xs text-slate-700 font-mono font-bold">
          {currentTime || '00:00:00 UTC'}
        </div>
      </div>
    </header>
  );
};
