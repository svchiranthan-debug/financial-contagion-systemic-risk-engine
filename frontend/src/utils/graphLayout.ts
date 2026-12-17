import { NetworkNode, NetworkEdge } from '@/types/network';
import { Node, Edge } from '@xyflow/react';

/**
 * Computes deterministic circular layout coordinates for bank nodes.
 */
export function layoutNetworkNodes(
  networkNodes: NetworkNode[],
  centerX = 450,
  centerY = 350,
  radius = 240
): Node[] {
  const n = networkNodes.length;
  if (n === 0) return [];

  return networkNodes.map((node, i) => {
    const angle = (2 * Math.PI * i) / n - Math.PI / 2;
    const x = centerX + radius * Math.cos(angle);
    const y = centerY + radius * Math.sin(angle);

    return {
      id: String(node.bank_id),
      type: 'bankNode',
      position: { x, y },
      data: {
        ...node,
      },
    };
  });
}

/**
 * Transforms interbank exposure records into ReactFlow styled edges.
 */
export function layoutNetworkEdges(networkEdges: NetworkEdge[]): Edge[] {
  return networkEdges.map((exp, i) => {
    const amount = parseFloat(exp.exposure_amount) || 0;
    const strokeWidth = Math.max(1.5, Math.min(5, amount / 90));

    return {
      id: `e-${exp.source_bank_id}-${exp.target_bank_id}-${i}`,
      source: String(exp.source_bank_id),
      target: String(exp.target_bank_id),
      animated: true,
      label: `₹${amount.toFixed(0)} Cr`,
      labelStyle: { fill: '#1E293B', fontSize: 11, fontFamily: 'JetBrains Mono', fontWeight: 600 },
      labelBgStyle: { fill: '#FFFFFF', fillOpacity: 0.95 },
      labelBgPadding: [4, 2] as [number, number],
      labelBgBorderRadius: 3,
      style: {
        stroke: '#475569',
        strokeWidth,
        opacity: 0.85,
      },
    };
  });
}
