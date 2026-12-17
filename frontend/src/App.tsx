import { useState } from 'react';
import { Navbar } from '@/components/navigation/Navbar';
import { Sidebar, ActiveTab } from '@/components/navigation/Sidebar';
import { OverviewDashboard } from '@/pages/OverviewDashboard';
import { NetworkExplorer } from '@/pages/NetworkExplorer';
import { BankDrillDownPage } from '@/pages/BankDrillDownPage';
import { ScenarioSimulationPage } from '@/pages/ScenarioSimulationPage';
import { ScenarioComparisonPage } from '@/pages/ScenarioComparisonPage';
import { CapitalBufferPage } from '@/pages/CapitalBufferPage';
import { MethodologyPage } from '@/pages/MethodologyPage';
import { ContagionTimelinePage } from '@/pages/ContagionTimelinePage';
import { SystemicRankingsPage } from '@/pages/SystemicRankingsPage';
import { FailureImpactPage } from '@/pages/FailureImpactPage';

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab | 'bank-drilldown'>('overview');
  const [selectedBankId, setSelectedBankId] = useState<number | null>(null);
  const [simulationTriggerBankId, setSimulationTriggerBankId] = useState<number | undefined>(5);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState<boolean>(false);
  const [refreshKey, setRefreshKey] = useState<number>(0);

  const handleNavigateToBank = (bankId: number) => {
    setSelectedBankId(bankId);
    setActiveTab('bank-drilldown');
  };

  const handleSimulateBankFailure = (bankId: number) => {
    setSimulationTriggerBankId(bankId);
    setActiveTab('stress-testing');
  };

  const handleRefreshAll = () => {
    setRefreshKey((k) => k + 1);
  };

  return (
    <div className="min-h-screen bg-[#F4F6F8] text-slate-900 flex flex-col font-sans">
      {/* Top Header */}
      <Navbar
        onRefreshAll={handleRefreshAll}
        isMobileMenuOpen={isMobileMenuOpen}
        onToggleMobileMenu={() => setIsMobileMenuOpen((open) => !open)}
      />

      {/* Main Layout Container */}
      <div className="flex flex-1">
        <Sidebar
          activeTab={activeTab === 'bank-drilldown' ? 'overview' : activeTab}
          onTabChange={(tab) => {
            setActiveTab(tab);
          }}
          isMobileOpen={isMobileMenuOpen}
          onCloseMobile={() => setIsMobileMenuOpen(false)}
        />

        {/* Dynamic Page Workspace */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full overflow-y-auto" key={refreshKey}>
          {activeTab === 'overview' && (
            <OverviewDashboard
              onNavigateToBank={handleNavigateToBank}
              onNavigateToTab={(tab) => setActiveTab(tab)}
            />
          )}

          {activeTab === 'network' && (
            <NetworkExplorer
              onNavigateToBank={handleNavigateToBank}
              onSimulateDefault={handleSimulateBankFailure}
            />
          )}

          {activeTab === 'bank-drilldown' && selectedBankId && (
            <BankDrillDownPage
              bankId={selectedBankId}
              onBack={() => setActiveTab('overview')}
              onSelectBank={(id) => setSelectedBankId(id)}
              onSimulateBankFailure={handleSimulateBankFailure}
            />
          )}

          {(activeTab === 'stress-testing' || activeTab === 'scenarios') && (
            <ScenarioSimulationPage
              initialDefaultBankId={simulationTriggerBankId}
              onNavigateToBank={handleNavigateToBank}
            />
          )}

          {activeTab === 'comparison' && <ScenarioComparisonPage />}

          {activeTab === 'capital-buffer' && <CapitalBufferPage />}

          {(activeTab === 'systemic-importance' || activeTab === 'rankings') && (
            <SystemicRankingsPage onNavigateToBank={handleNavigateToBank} />
          )}

          {activeTab === 'methodology' && <MethodologyPage />}

          {activeTab === 'timeline' && <ContagionTimelinePage />}

          {activeTab === 'failure-impact' && (
            <FailureImpactPage onNavigateToBank={handleNavigateToBank} />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
