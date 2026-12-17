import React, { useEffect, useState, useMemo, useCallback } from 'react';
import {
  ReactFlow,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  BackgroundVariant,
  Node,
  Edge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { fetchNetworkGraph } from '@/api/network';
import { NetworkGraphResponse, NetworkNode } from '@/types/network';
import { CustomBankNode } from '@/components/network/CustomBankNode';
import { NetworkLegend } from '@/components/network/NetworkLegend';
import { BankDetailsPanel } from '@/components/network/BankDetailsPanel';
import { SectionHeader } from '@/components/common/SectionHeader';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ErrorAlert } from '@/components/common/ErrorAlert';
import { SolvencyDistributionChart } from '@/components/charts/SolvencyDistributionChart';
import { layoutNetworkNodes, layoutNetworkEdges } from '@/utils/graphLayout';
import { formatINR } from '@/utils/formatters';
import { ShieldCheck, Info } from 'lucide-react';

interface NetworkExplorerProps {
  onNavigateToBank: (bankId: number) => void;
  onSimulateDefault?: (bankId: number) => void;
}

export const NetworkExplorer: React.FC<NetworkExplorerProps> = ({
  onNavigateToBank,
  onSimulateDefault,
}) => {
  const [data, setData] = useState<NetworkGraphResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedBank, setSelectedBank] = useState<NetworkNode | null>(null);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const nodeTypes = useMemo(() => ({ bankNode: CustomBankNode }), []);

  const loadGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      const graph = await fetchNetworkGraph();
      setData(graph);

      const flowNodes = layoutNetworkNodes(graph.nodes);
      const flowEdges = layoutNetworkEdges(graph.edges);
      setNodes(flowNodes);
      setEdges(flowEdges);

      // Default select Bank E (ID 5) if present
      const defaultSelected =
        graph.nodes.find((n) => n.bank_id === 5) || graph.nodes[0] || null;
      setSelectedBank(defaultSelected);
    } catch (err: any) {
      setError(err.message || 'Failed to load network graph data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadGraph();
  }, []);

  const handleNodeClick = useCallback((_: React.MouseEvent, node: any) => {
    const bankData = node.data as NetworkNode;
    setSelectedBank(bankData);
  }, []);

  const handleSelectBankById = useCallback(
    (id: number) => {
      if (data) {
        const found = data.nodes.find((n) => n.bank_id === id);
        if (found) setSelectedBank(found);
      }
    },
    [data]
  );

  const handleSimulate = useCallback(
    (id: number) => {
      if (onSimulateDefault) {
        onSimulateDefault(id);
      } else {
        onNavigateToBank(id);
      }
    },
    [onSimulateDefault, onNavigateToBank]
  );

  if (loading)
    return <LoadingSpinner message="Calculating network centrality, PageRank, and edge topology..." />;
  if (error) return <ErrorAlert message={error} onRetry={loadGraph} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Interbank Exposure & Contagion Network"
        subtitle="Directed topological credit graph representing bilateral claims (Lender → Borrower) and systemic centrality"
        badge={`${data.summary.node_count} BANKS • ${data.summary.edge_count} CLAIMS`}
      />

      {/* Network Overview Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-3.5 rounded-lg bg-white border border-slate-200 text-xs shadow-xs">
        <div>
          <span className="text-slate-500 block text-[10px] uppercase font-mono">
            Total Interbank Exposure
          </span>
          <span className="text-base font-bold text-slate-900 num-mono">
            {formatINR(data.summary.total_exposure, 0)}
          </span>
        </div>
        <div>
          <span className="text-slate-500 block text-[10px] uppercase font-mono">
            Average Claim Size
          </span>
          <span className="text-base font-bold text-slate-900 num-mono">
            {formatINR(data.summary.average_exposure, 0)}
          </span>
        </div>
        <div>
          <span className="text-slate-500 block text-[10px] uppercase font-mono">
            Largest Bilateral Exposure
          </span>
          <span className="text-base font-bold text-slate-900 num-mono">
            {formatINR(data.summary.maximum_exposure, 0)}
          </span>
        </div>
        <div>
          <span className="text-slate-500 block text-[10px] uppercase font-mono">
            Network Connectivity
          </span>
          <span className="text-base font-bold text-emerald-700 num-mono font-mono">
            {(
              (data.summary.edge_count /
                (data.summary.node_count * (data.summary.node_count - 1 || 1))) *
              100
            ).toFixed(1)}
            % Density
          </span>
        </div>
      </div>

      {/* Main Visualizer + Side Panel Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Left 2 Cols: ReactFlow Directed Graph */}
        <div className="lg:col-span-2 relative w-full h-[580px] rounded-lg border border-slate-200 bg-white overflow-hidden shadow-xs">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            nodeTypes={nodeTypes}
            onNodeClick={handleNodeClick}
            fitView
            attributionPosition="bottom-left"
            minZoom={0.2}
            maxZoom={2.5}
          >
            <Background color="#CBD5E1" gap={20} size={1} variant={BackgroundVariant.Dots} />
            <Controls className="!bg-white !border-slate-200 !shadow-xs !text-slate-700" />
          </ReactFlow>

          {/* Floating Legend */}
          <div className="absolute bottom-4 right-4 z-10 max-w-xs">
            <NetworkLegend />
          </div>
        </div>

        {/* Right Col: Selected Bank Inspection Side Panel */}
        <div className="lg:col-span-1">
          {selectedBank ? (
            <BankDetailsPanel
              bank={selectedBank}
              edges={data.edges}
              onClose={() => setSelectedBank(null)}
              onSelectBank={handleSelectBankById}
              onSimulateFailure={handleSimulate}
            />
          ) : (
            <div className="inst-card p-6 h-full flex flex-col items-center justify-center text-center text-slate-400 space-y-2">
              <Info className="w-8 h-8 text-slate-300" />
              <p className="font-semibold text-xs text-slate-700">No Institution Selected</p>
              <p className="text-[11px] text-slate-500 max-w-xs">
                Click any bank card in the network graph to inspect bilateral credit claims, counterparty debtors, and creditor relationships.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Institutional Capital Adequacy Bar Distribution */}
      <div className="inst-card p-4 space-y-3">
        <div className="flex items-center justify-between pb-2 border-b border-slate-200">
          <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wide flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-slate-700" />
            Institutional Capital Adequacy Ratios (CAR) vs Regulatory 8.00% Threshold
          </h3>
          <span className="text-[11px] text-slate-500 font-mono">BASEL III MINIMUM = 8.0%</span>
        </div>
        <SolvencyDistributionChart nodes={data.nodes} />
      </div>
    </div>
  );
};
