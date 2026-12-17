import { useState } from 'react';
import { SectionHeader } from '@/components/common/SectionHeader';
import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  Network,
  Activity,
  Layers,
  TrendingDown,
  Scale,
  RefreshCw,
  AlertCircle,
  BarChart3,
  Flame,
} from 'lucide-react';

interface MethodologySection {
  id: string;
  title: string;
  subtitle: string;
  icon: any;
  plainText: string;
  equationSummary?: string;
  mathDetails?: string;
  parameters?: { name: string; symbol: string; value: string; desc: string }[];
}

export const MethodologyPage: React.FC = () => {
  const [expandedId, setExpandedId] = useState<string | null>('credit-contagion');

  const sections: MethodologySection[] = [
    {
      id: 'financial-network',
      title: '1. Financial Network Representation',
      subtitle: 'Directed weighted graph of bilateral counterparty credit claims',
      icon: Network,
      plainText:
        'The interbank financial system is modeled as a directed graph G = (V, E) where nodes V represent banking institutions and directed edges E represent contractual lending claims. A directed edge from Bank i to Bank j indicates that Bank i is the lender/creditor and Bank j is the borrower/debtor.',
      equationSummary: 'E_{ij} = \\text{Nominal interbank claim of Lender } i \\text{ against Borrower } j',
      mathDetails:
        'The interbank exposure matrix is defined as E \\in \\mathbb{R}_+^{N \\times N}, where E_{ij} \\ge 0 represents the outstanding nominal claim of bank i on bank j, with E_{ii} = 0 (no self-exposure). Total interbank assets of bank i are A_i^{IB} = \\sum_j E_{ij} and total interbank liabilities of bank j are L_j^{IB} = \\sum_i E_{ij}.',
      parameters: [
        { name: 'Nodes', symbol: 'N', value: '5 Banks', desc: 'Regulated financial entities' },
        { name: 'Edges', symbol: 'E', value: '4 Exposures', desc: 'Directed interbank loans' },
        { name: 'Total Claims', symbol: '∑ E_ij', value: '₹1,150.00 Cr', desc: 'Aggregate interbank volume' },
      ],
    },
    {
      id: 'credit-contagion',
      title: '2. Credit Contagion & Loss Transmission',
      subtitle: 'Eisenberg-Noe sequential counterparty loss propagation',
      icon: Activity,
      plainText:
        'When a borrowing institution defaults, its creditors cannot recover 100% of their outstanding claims. Creditors write down the unrecovered fraction of the exposure against their Tier 1 equity capital. If a creditor’s remaining capital falls below the regulatory threshold, it defaults in the subsequent round, transmitting secondary losses through the network.',
      equationSummary: 'L_{i, t+1}^{\\text{credit}} = \\sum_{j \\in \\mathcal{D}_t} E_{ij} \\cdot (1 - R_j)',
      mathDetails:
        'Let \\mathcal{D}_t be the set of institutions that default in round t. For each lender i, the credit loss incurred is L_{i, t+1}^{\\text{credit}} = \\sum_{j \\in \\mathcal{D}_t} E_{ij} (1 - R_j), where R_j \\in [0, 1] is the recovery rate. This loss directly deducts from Tier 1 Capital: C_i(t+1) = C_i(t) - L_{i, t+1}.',
      parameters: [
        { name: 'Recovery Rate', symbol: 'R', value: '0% - 25%', desc: 'Asset liquidation recovery fraction' },
        { name: 'Capital Reduction', symbol: 'ΔC', value: 'Exact write-down', desc: 'Direct Tier 1 capital deduction' },
      ],
    },
    {
      id: 'capital-adequacy',
      title: '3. Capital Adequacy & Solvency Thresholds',
      subtitle: 'Capital-to-Risk-Weighted-Assets (CAR) insolvency condition',
      icon: Scale,
      plainText:
        'Each bank maintains Risk-Weighted Assets (RWA). A bank is deemed SOLVENT if its Capital Adequacy Ratio (CAR = Capital / RWA) is at or above the regulatory threshold (default 8.00%). When CAR falls between 0% and 8.00%, the bank is DISTRESSED. When CAR reaches or breaches the threshold, the bank enters DEFAULT and ceases interbank debt payments.',
      equationSummary: '\\text{CAR}_i(t) = \\frac{C_i(t)}{\\text{RWA}_i} \\ge \\tau = 8.00\\%',
      mathDetails:
        'Solvency rule: If \\text{CAR}_i(t) < \\tau, bank i transitions to DEFAULT status (default cause: CONTAGION_INDUCED) and is added to the newly defaulted queue for round t+1.',
      parameters: [
        { name: 'Solvency Threshold', symbol: 'τ', value: '8.00%', desc: 'Regulatory minimum capital ratio' },
        { name: 'System Total Capital', symbol: 'C_sys', value: '₹3,300.00 Cr', desc: 'Aggregate initial loss-absorption' },
      ],
    },
    {
      id: 'liquidity-shocks',
      title: '4. Liquidity Outflow Shocks',
      subtitle: 'Short-term liability run requirements',
      icon: Layers,
      plainText:
        'A liquidity shock models sudden deposit or wholesale funding runs. Each bank faces an immediate cash outflow requirement proportional to its total short-term liabilities. The bank first exhausts its cash reserves to meet the outflow. If cash is insufficient, it incurs a liquidity shortfall and must engage in forced asset sales.',
      equationSummary: '\\text{Outflow}_i = \\lambda \\cdot L_i, \\quad \\text{Shortfall}_i = \\max(0, \\text{Outflow}_i - \\text{Cash}_i)',
      mathDetails:
        'Let \\lambda \\in [0, 1] be the liquidity shock ratio. Cash is consumed first: \\text{RemainingCash}_i = \\max(0, \\text{Cash}_i - \\text{Outflow}_i). If \\text{Outflow}_i > \\text{Cash}_i, \\text{Shortfall}_i = \\text{Outflow}_i - \\text{Cash}_i must be covered via sequential asset liquidation.',
      parameters: [
        { name: 'Liquidity Shock', symbol: 'λ', value: '0% - 40%', desc: 'Short-term outflow fraction' },
        { name: 'Cash Buffer', symbol: 'Cash', value: '₹500 - ₹1000 Cr', desc: 'Immediate liquid reserves' },
      ],
    },
    {
      id: 'forced-asset-sales',
      title: '5. Forced Asset Fire-Sales & Priority',
      subtitle: 'Sequential liquidation of securities to cover liquidity deficits',
      icon: Flame,
      plainText:
        'When facing a liquidity deficit, banks liquidate non-cash marketable assets following a strict pecking order: Government Bonds first, then Corporate Bonds, and finally Equities. If asset prices have dropped below par, the bank suffers realized fire-sale liquidation losses.',
      equationSummary: '\\text{Proceeds} = Q_{\\text{sold}} \\cdot p(t), \\quad \\text{Realized Loss} = Q_{\\text{sold}} \\cdot (1 - p(t))',
      mathDetails:
        'Liquidation pecking order: (1) Government Bonds (lowest haircut/impact), (2) Corporate Bonds, (3) Equities (highest haircut/impact). The nominal quantity liquidated to cover shortfall S is Q_{\\text{sold}} = \\min(H_{i, k}, S / p_k), yielding cash proceeds Q_{\\text{sold}} \\cdot p_k and realized capital loss Q_{\\text{sold}} \\cdot (1 - p_k).',
      parameters: [
        { name: 'Priority 1', symbol: 'Govt Bonds', value: '50% Portfolio', desc: 'High liquidity, low impact' },
        { name: 'Priority 2', symbol: 'Corp Bonds', value: '35% Portfolio', desc: 'Moderate liquidity' },
        { name: 'Priority 3', symbol: 'Equities', value: '15% Portfolio', desc: 'Volatile, high price impact' },
      ],
    },
    {
      id: 'market-price-impact',
      title: '6. Endogenous Market Price Impact',
      subtitle: 'Greenwood, Landier & Thesmar (2015) price depression model',
      icon: TrendingDown,
      plainText:
        'Large simultaneous asset sales overwhelm market liquidity, depressing the market clearing price. The price decline is proportional to total sales volume across all banks relative to asset market depth, amplified by a market elasticity multiplier.',
      equationSummary: 'p_k(t+1) = p_k(t) \\cdot \\exp\\left( -\\mu \\cdot c_k \\cdot \\frac{\\sum_i Q_{i, k}}{D_k} \\right)',
      mathDetails:
        'Linear price impact formulation: \\Delta p_k = -\\min\\left(\\text{MaxImpact}_k, \\mu \\cdot c_k \\cdot \\frac{\\text{Total Sales}_k}{D_k}\\right). Base parameters: Govt Bonds (c = 0.0001, max 10%), Corp Bonds (c = 0.0003, max 25%), Equities (c = 0.0008, max 40%).',
      parameters: [
        { name: 'Market Elasticity', symbol: 'μ', value: '1.00x', desc: 'Fire-sale market sensitivity' },
        { name: 'Max Price Impact', symbol: 'MaxΔp', value: '10% - 40%', desc: 'Hard price floors per asset class' },
      ],
    },
    {
      id: 'mark-to-market-losses',
      title: '7. Mark-to-Market (MTM) Cross-Holding Cascades',
      subtitle: 'Indirect contagion through common asset portfolio devaluation',
      icon: Layers,
      plainText:
        'When market prices drop due to fire-sales by distressed banks, ALL other banks holding the same asset class must revalue their portfolios down to the new market price. This creates mark-to-market capital losses even for institutions with ZERO direct counterparty credit exposure.',
      equationSummary: 'L_{i, k}^{\\text{MTM}} = H_{i, k} \\cdot (p_k^{\\text{before}} - p_k^{\\text{after}})',
      mathDetails:
        'For each bank i and asset class k, the unrealized MTM loss is deducted from bank equity: \\Delta C_i^{\\text{MTM}} = \\sum_k H_{i, k}(t) \\cdot (p_k(t-1) - p_k(t)). This can push previously safe banks into insolvency, triggering further waves of forced asset sales.',
      parameters: [
        { name: 'Common Exposure', symbol: 'H_ik', value: 'Non-cash Assets', desc: 'Overlapping portfolio assets' },
        { name: 'MTM Deduction', symbol: 'ΔC_MTM', value: 'Direct from Capital', desc: 'Equity impairment' },
      ],
    },
    {
      id: 'debtrank',
      title: '8. Battiston et al. DebtRank Metric',
      subtitle: 'Systemic distress fraction measuring recursive network vulnerability',
      icon: BarChart3,
      plainText:
        'DebtRank is a macroprudential metric measuring the total fraction of banking system equity destroyed by an initial shock. It ranges from 0.0% (no systemic damage) to 100.0% (total destruction of all banking sector capital).',
      equationSummary: '\\text{DebtRank} = \\frac{\\sum_{i=1}^N \\text{Capital Loss}_i}{\\sum_{i=1}^N \\text{Initial Capital}_i} = \\frac{\\text{Total Systemic Loss}}{C_{\\text{sys}}}',
      mathDetails:
        'DebtRank synthesizes both direct counterparty credit defaults and indirect market fire-sale spillover losses into a single standardized index of systemic vulnerability.',
      parameters: [
        { name: 'Bank E (0% Shock)', symbol: 'DebtRank', value: '30.00%', desc: '₹990 Cr capital loss' },
        { name: 'Bank E (20% Shock)', symbol: 'DebtRank', value: '43.65%', desc: '₹1,440.47 Cr capital loss' },
        { name: 'Bank E (40% Shock)', symbol: 'DebtRank', value: '77.45%', desc: '₹2,555.80 Cr capital loss' },
      ],
    },
    {
      id: 'scenario-isolation',
      title: '9. In-Memory State Isolation & Database Immutability',
      subtitle: 'Zero mutation architecture guaranteeing deterministic reproducibility',
      icon: RefreshCw,
      plainText:
        'All stress-test simulations execute on isolated, ephemeral in-memory working state copies. The underlying relational database (SQLite/PostgreSQL) and seed entity tables are 100% immutable and undergo zero mutations during scenario runs.',
      equationSummary: '\\text{State}(t) = \\text{deepcopy}(\\text{BaselineState}) \\implies \\text{DB}_{\\text{unmutated}}',
      mathDetails:
        'Ensures that running Scenario A followed by Scenario B produces bit-for-bit identical results to running Scenario B alone in a clean session.',
      parameters: [
        { name: 'Isolation Guarantee', symbol: 'State', value: '100% Ephemeral', desc: 'Deep-copied working memory' },
        { name: 'DB Mutation', symbol: 'Writes', value: '0 writes / run', desc: 'Guaranteed database immutability' },
      ],
    },
    {
      id: 'model-limitations',
      title: '10. Model Assumptions & Scope Limitations',
      subtitle: 'Transparent boundary declaration for research and educational use',
      icon: AlertCircle,
      plainText:
        'This engine is a calibrated macroeconomic simulation tool designed for research, academic analysis, and interview demonstration. It is NOT a Basel III, CCAR, or real-time regulatory compliance reporting system.',
      equationSummary: '\\text{Educational & Research Model} \\neq \\text{Production Regulatory Compliance Engine}',
      mathDetails:
        'Key simplifications: (1) Deterministic single-day or multi-round time horizons without behavioral game-theoretic bargaining; (2) Calibrated linear price impact functions; (3) Stylized balance sheets and discrete asset categories; (4) Zero central bank discretionary bailouts unless explicitly simulated as capital buffer injections.',
      parameters: [
        { name: 'Time Horizon', symbol: 't', value: 'Round-based', desc: 'Discrete propagation rounds' },
        { name: 'Regulatory Scope', symbol: 'Compliance', value: 'Non-regulatory', desc: 'Synthetic educational research' },
      ],
    },
  ];

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Systemic Contagion & Stress-Testing Methodology"
        subtitle="Mathematical specifications, transmission channels, and algorithmic formulations of the dual-channel contagion engine"
        badge="METHODOLOGY SPECIFICATION"
      />

      {/* Prominent Educational Notice */}
      <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-xs space-y-2 text-xs text-slate-700">
        <div className="flex items-center gap-2 font-bold text-slate-900 uppercase">
          <BookOpen className="w-4 h-4 text-slate-700" />
          <span>Research & Educational Model Notice</span>
        </div>
        <p className="leading-relaxed">
          The <span className="font-bold text-slate-900">Systemic Risk Observatory</span> implements a stylized, deterministic macroprudential simulation engine combining <span className="font-semibold text-slate-900">Eisenberg-Noe (2001)</span> counterparty credit default cascades with <span className="font-semibold text-slate-900">Greenwood, Landier & Thesmar (2015)</span> liquidity fire-sales and common asset holding mark-to-market depreciation. This is a synthetic research and demonstration platform, not a Basel III or CCAR regulatory compliance tool.
        </p>
      </div>

      {/* Accordion List of Sections */}
      <div className="space-y-3">
        {sections.map((sec) => {
          const isExpanded = expandedId === sec.id;
          const Icon = sec.icon;

          return (
            <div
              key={sec.id}
              className="inst-card overflow-hidden transition-all duration-150"
            >
              {/* Header / Click Target */}
              <button
                onClick={() => setExpandedId(isExpanded ? null : sec.id)}
                className="w-full p-4 flex items-center justify-between text-left hover:bg-slate-50 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded bg-slate-100 text-slate-800">
                    <Icon className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
                      {sec.title}
                    </h3>
                    <p className="text-[11px] text-slate-500">{sec.subtitle}</p>
                  </div>
                </div>
                {isExpanded ? (
                  <ChevronDown className="w-4 h-4 text-slate-500" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-slate-500" />
                )}
              </button>

              {/* Expanded Body */}
              {isExpanded && (
                <div className="px-5 pb-5 pt-2 border-t border-slate-200 space-y-4 text-xs">
                  <p className="text-slate-700 leading-relaxed">{sec.plainText}</p>

                  {/* Core Equation Box */}
                  {sec.equationSummary && (
                    <div className="p-3 rounded bg-slate-900 text-white font-mono text-xs space-y-1">
                      <span className="text-[10px] text-slate-400 uppercase tracking-widest block">
                        Mathematical Formulation:
                      </span>
                      <p className="text-slate-100 font-semibold">{sec.equationSummary}</p>
                    </div>
                  )}

                  {/* Mathematical Details */}
                  {sec.mathDetails && (
                    <div className="p-3 rounded bg-slate-50 border border-slate-200 text-slate-700 text-[11px] leading-relaxed">
                      <span className="font-bold text-slate-900 block mb-1">
                        Technical Mechanics:
                      </span>
                      {sec.mathDetails}
                    </div>
                  )}

                  {/* Parameters Strip */}
                  {sec.parameters && (
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-1">
                      {sec.parameters.map((param, pIdx) => (
                        <div
                          key={pIdx}
                          className="p-2.5 rounded bg-slate-50 border border-slate-200"
                        >
                          <div className="flex justify-between items-center text-[10px] text-slate-500 font-mono">
                            <span>{param.name}</span>
                            <span className="font-bold text-slate-800">{param.symbol}</span>
                          </div>
                          <div className="font-bold text-slate-900 text-xs mt-0.5 font-mono">
                            {param.value}
                          </div>
                          <div className="text-[10px] text-slate-600 mt-0.5">{param.desc}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
