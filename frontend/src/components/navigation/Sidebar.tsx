import React, { useEffect } from 'react';
import {
  LayoutDashboard,
  Share2,
  PlaySquare,
  GitCompare,
  ShieldCheck,
  ListOrdered,
  BookOpen,
  X,
  Shield,
} from 'lucide-react';

export type ActiveTab =
  | 'overview'
  | 'network'
  | 'scenarios'
  | 'stress-testing'
  | 'comparison'
  | 'capital-buffer'
  | 'systemic-importance'
  | 'rankings'
  | 'methodology'
  | 'timeline'
  | 'failure-impact';

interface SidebarProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onTabChange,
  isMobileOpen = false,
  onCloseMobile,
}) => {
  const menuItems: { id: ActiveTab; label: string; icon: React.ElementType; badge?: string }[] = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'network', label: 'Network', icon: Share2, badge: 'GRAPH' },
    { id: 'stress-testing', label: 'Stress Testing', icon: PlaySquare, badge: 'DUAL' },
    { id: 'comparison', label: 'Scenario Comparison', icon: GitCompare },
    { id: 'capital-buffer', label: 'Capital Buffer', icon: ShieldCheck, badge: 'BUFFER' },
    { id: 'systemic-importance', label: 'Systemic Importance', icon: ListOrdered },
    { id: 'methodology', label: 'Methodology', icon: BookOpen },
  ];

  // Close drawer on ESC key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isMobileOpen) {
        onCloseMobile?.();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isMobileOpen, onCloseMobile]);

  const handleSelectTab = (id: ActiveTab) => {
    onTabChange(id);
    onCloseMobile?.();
  };

  const renderNavContent = (isMobileDrawer: boolean) => (
    <div className="flex flex-col justify-between h-full p-3.5 bg-white">
      <div className="space-y-5">
        <div>
          <div className="flex items-center justify-between px-2.5 mb-2">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
              Observatory Modules
            </p>
            {isMobileDrawer && (
              <button
                onClick={onCloseMobile}
                aria-label="Close mobile menu"
                className="md:hidden p-1 rounded text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          <nav className="space-y-1">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isItemActive =
                activeTab === item.id ||
                (item.id === 'stress-testing' && activeTab === 'scenarios') ||
                (item.id === 'systemic-importance' && activeTab === 'rankings');

              return (
                <button
                  key={item.id}
                  onClick={() => handleSelectTab(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded text-xs font-semibold transition-colors ${
                    isItemActive
                      ? 'bg-slate-900 text-white shadow-xs'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100 border border-transparent'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Icon className={`w-4 h-4 ${isItemActive ? 'text-white' : 'text-slate-500'}`} />
                    <span>{item.label}</span>
                  </div>
                  {item.badge && (
                    <span
                      className={`px-1.5 py-0.5 rounded text-[9px] font-bold num-mono ${
                        isItemActive
                          ? 'bg-slate-800 text-slate-200 border border-slate-700'
                          : 'bg-slate-100 text-slate-600 border border-slate-200'
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Financial Domain Model Specifications */}
        <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-[11px] text-slate-600 space-y-1.5">
          <div className="font-bold text-slate-900 flex items-center justify-between text-[11px]">
            <span className="flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-slate-700" />
              MODEL PARAMETERS
            </span>
            <span className="text-[9px] font-mono px-1 py-0.2 rounded bg-emerald-100 text-emerald-800 font-bold">
              FROZEN
            </span>
          </div>
          <div className="flex justify-between border-t border-slate-200 pt-1.5">
            <span>Solvency Threshold (τ)</span>
            <span className="font-mono text-slate-900 font-bold">8.00%</span>
          </div>
          <div className="flex justify-between">
            <span>Govt Bonds Haircut</span>
            <span className="font-mono text-slate-900 font-semibold">2.0%</span>
          </div>
          <div className="flex justify-between">
            <span>Corp Bonds Haircut</span>
            <span className="font-mono text-slate-900 font-semibold">10.0%</span>
          </div>
          <div className="flex justify-between">
            <span>Equities Haircut</span>
            <span className="font-mono text-slate-900 font-semibold">25.0%</span>
          </div>
        </div>
      </div>

      {/* Terminal Footer */}
      <div className="border-t border-slate-200 pt-3 text-[10px] text-slate-500 text-center font-mono">
        Systemic Risk Observatory • v1.0.0
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside className="hidden md:block w-60 border-r border-slate-200 bg-white shrink-0 min-h-[calc(100vh-3.5rem)]">
        {renderNavContent(false)}
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {isMobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden animate-in fade-in duration-150">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="fixed inset-y-0 left-0 w-72 bg-white border-r border-slate-200 shadow-2xl z-50 animate-in slide-in-from-left duration-200">
            {renderNavContent(true)}
          </div>
        </div>
      )}
    </>
  );
};
