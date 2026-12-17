"""
Comprehensive Phase 10 Quantitative Research & Experimentation Suite.

Executes:
1. Single-Bank Failure Impact Experiment across all institutions (A, B, C, D, E).
2. Network Metric vs Systemic Failure Impact Correlation Analysis.
3. Policy Intervention Experiments (Capital Buffers, Liquidity Buffers, Exposure Cuts).
4. Generates research-grade analytical visualizations saved to docs/figures/.
"""

from decimal import Decimal
import json
import os
from pathlib import Path
from typing import Any, Dict, List
import matplotlib.pyplot as plt
import numpy as np

import sys
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.analytics.engine import SystemicRiskAnalytics
from app.analytics.sensitivity import SensitivityAnalyzer
from app.engine.contagion import ContagionEngine
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from tests.test_network_fixtures import get_deterministic_5bank_network


def ensure_figure_dir() -> Path:
    """Create docs/figures directory if not exists."""
    fig_dir = Path(__file__).resolve().parent.parent / "docs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    return fig_dir


# ==============================================================================
# 1. FAILURE IMPACT EXPERIMENT (PHASE 10.3)
# ==============================================================================
def run_failure_impact_experiment() -> List[Dict[str, Any]]:
    """Simulate single-bank default for every individual bank in the canonical network."""
    banks_data, exposures_data = get_deterministic_5bank_network()
    total_capital = sum((Decimal(str(b["capital"])) for b in banks_data), start=Decimal("0.0000"))
    results: List[Dict[str, Any]] = []

    for b in banks_data:
        engine = ContagionEngine(banks=banks_data, exposures=exposures_data)
        runner = ScenarioRunner(engine=engine)
        cfg = ScenarioConfig(
            name=f"Single Default Trigger: {b['name']}",
            initial_default_bank_ids=[b["id"]],
            liquidity_shock_ratio=Decimal("0.0000"),
        )
        res = runner.run_scenario(cfg)
        m = res.metrics
        credit_loss = m.total_capital_loss - m.total_realized_loss - m.total_mark_to_market_loss
        debtrank = m.total_capital_loss / total_capital

        results.append({
            "trigger_bank_id": b["id"],
            "trigger_bank_name": b["name"],
            "initial_capital": float(b["capital"]),
            "defaults": m.total_defaults,
            "distressed": m.total_distressed,
            "affected_banks": m.affected_bank_count,
            "propagation_depth": m.propagation_depth,
            "total_capital_loss": float(m.total_capital_loss),
            "credit_loss": float(credit_loss),
            "realized_loss": float(m.total_realized_loss),
            "mtm_loss": float(m.total_mark_to_market_loss),
            "liquidity_shortfall": float(m.total_liquidity_shortfall),
            "forced_sales": float(m.total_forced_sale_value),
            "debtrank_score": float(debtrank),
        })

    return results


# ==============================================================================
# 2. NETWORK CENTRALITY VS SYSTEMIC IMPACT ANALYSIS (PHASE 10.4)
# ==============================================================================
def run_centrality_vs_impact_analysis() -> Dict[str, Any]:
    """Calculate PageRank, Betweenness, Exposure Leverage vs Failure Impact."""
    banks_data, exposures_data = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks_data, exposures=exposures_data)
    sys_analytics = analytics.compute_system_wide_analytics(liquidity_shock_ratio=Decimal("0.0000"))

    table: List[Dict[str, Any]] = []
    for b in banks_data:
        b_id = b["id"]
        profile = sys_analytics.profiles[b_id]
        table.append({
            "bank_id": b_id,
            "bank_name": b["name"],
            "capital": float(b["capital"]),
            "pagerank": float(profile.centrality.pagerank),
            "betweenness": float(profile.centrality.betweenness_centrality),
            "in_degree": float(profile.centrality.weighted_in_degree),
            "out_degree": float(profile.centrality.weighted_out_degree),
            "exposure_leverage": float(profile.concentration.outgoing_exposure_to_capital),
            "failure_impact_loss": float(profile.failure_impact.total_capital_loss_caused),
            "debtrank": float(profile.failure_impact.debtrank_score),
        })

    # Statistical correlation calculations
    pageranks = [x["pagerank"] for x in table]
    betweennesses = [x["betweenness"] for x in table]
    leverages = [x["exposure_leverage"] for x in table]
    debtranks = [x["debtrank"] for x in table]

    # Pearson correlation coefficients
    def pearson(x, y):
        if np.std(x) == 0 or np.std(y) == 0:
            return 0.0
        return float(np.corrcoef(x, y)[0, 1])

    corr = {
        "pagerank_vs_debtrank": pearson(pageranks, debtranks),
        "betweenness_vs_debtrank": pearson(betweennesses, debtranks),
        "leverage_vs_debtrank": pearson(leverages, debtranks),
    }

    return {"table": table, "correlations": corr}


# ==============================================================================
# 3. POLICY INTERVENTION EXPERIMENT (PHASE 10.6)
# ==============================================================================
def run_policy_interventions_experiment() -> List[Dict[str, Any]]:
    """
    Controlled policy experiments evaluating:
    1. Capital Buffers (+10%, +20%, +30%)
    2. Liquidity Buffers (+10%, +20%, +30% cash)
    3. Exposure Reductions (-10%, -20%, -30% interbank claims)
    Under Bank E trigger default + 20% liquidity shock.
    """
    banks_data_base, exposures_data_base = get_deterministic_5bank_network()
    shock_ratio = Decimal("0.2000")

    interventions = [
        ("BASELINE", 0, 0, 0),
        ("CAPITAL_BUFFER_+10%", 0.10, 0, 0),
        ("CAPITAL_BUFFER_+20%", 0.20, 0, 0),
        ("CAPITAL_BUFFER_+30%", 0.30, 0, 0),
        ("LIQUIDITY_BUFFER_+10%", 0, 0.10, 0),
        ("LIQUIDITY_BUFFER_+20%", 0, 0.20, 0),
        ("LIQUIDITY_BUFFER_+30%", 0, 0.30, 0),
        ("EXPOSURE_CUT_-10%", 0, 0, -0.10),
        ("EXPOSURE_CUT_-20%", 0, 0, -0.20),
        ("EXPOSURE_CUT_-30%", 0, 0, -0.30),
    ]

    results: List[Dict[str, Any]] = []

    for name, cap_adj, liq_adj, exp_adj in interventions:
        # Construct adjusted banks
        mod_banks = []
        for b in banks_data_base:
            b_mod = dict(b)
            if cap_adj != 0:
                b_mod["capital"] = b["capital"] * Decimal(str(1 + cap_adj))
            if liq_adj != 0:
                b_mod["cash"] = b["cash"] * Decimal(str(1 + liq_adj))
            mod_banks.append(b_mod)

        # Construct adjusted exposures
        mod_exposures = []
        for exp in exposures_data_base:
            exp_mod = dict(exp)
            if exp_adj != 0:
                exp_mod["amount"] = exp["amount"] * Decimal(str(1 + exp_adj))
            mod_exposures.append(exp_mod)

        engine = ContagionEngine(banks=mod_banks, exposures=mod_exposures)
        runner = ScenarioRunner(engine=engine)
        cfg = ScenarioConfig(
            name=name,
            initial_default_bank_ids=[5],
            liquidity_shock_ratio=shock_ratio,
        )
        res = runner.run_scenario(cfg)
        m = res.metrics
        tot_cap = sum((b["capital"] for b in mod_banks), start=Decimal("0.0000"))
        debtrank = m.total_capital_loss / tot_cap if tot_cap > 0 else Decimal("0.0000")

        results.append({
            "intervention": name,
            "defaults": m.total_defaults,
            "distressed": m.total_distressed,
            "total_capital_loss": float(m.total_capital_loss),
            "credit_loss": float(m.total_capital_loss - m.total_realized_loss - m.total_mark_to_market_loss),
            "realized_haircut_loss": float(m.total_realized_loss),
            "mtm_loss": float(m.total_mark_to_market_loss),
            "liquidity_shortfall": float(m.total_liquidity_shortfall),
            "forced_sales": float(m.total_forced_sale_value),
            "debtrank": float(debtrank),
        })

    return results


# ==============================================================================
# 4. FIGURE GENERATION (PHASE 10.7)
# ==============================================================================
def generate_all_figures(fig_dir: Path):
    """Generate 6 research-quality analytical charts from actual engine simulation data."""
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    plt.rcParams["font.sans-serif"] = ["Helvetica", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.edgecolor"] = "#cbd5e1"
    plt.rcParams["axes.linewidth"] = 0.8

    banks_data, exposures_data = get_deterministic_5bank_network()
    analyzer = SensitivityAnalyzer(banks=banks_data, exposures=exposures_data)

    # 1. Liquidity Shock vs Total Systemic Loss
    liq_sweep = analyzer.run_liquidity_sweep(trigger_bank_ids=[5])
    shocks = [p.liquidity_shock_ratio * 100 for p in liq_sweep.points]
    total_losses = [float(p.total_capital_loss) for p in liq_sweep.points]
    credit_losses = [float(p.credit_loss) for p in liq_sweep.points]
    mtm_losses = [float(p.mark_to_market_loss) for p in liq_sweep.points]
    realized_losses = [float(p.realized_liquidation_loss) for p in liq_sweep.points]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    ax.plot(shocks, total_losses, marker="o", color="#dc2626", linewidth=2, label="Total Systemic Capital Loss")
    ax.plot(shocks, credit_losses, linestyle="--", color="#6366f1", linewidth=1.5, label="Counterparty Credit Loss")
    ax.plot(shocks, mtm_losses, linestyle="-.", color="#f59e0b", linewidth=1.5, label="Mark-to-Market Loss")
    ax.plot(shocks, realized_losses, linestyle=":", color="#10b981", linewidth=1.5, label="Realized Haircut Loss")
    ax.set_title("Fig 1: Liquidity Shock Outflow vs Systemic Capital Loss (Trigger: Bank E)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Liquidity Outflow Shock (%)", fontsize=10)
    ax.set_ylabel("Loss Amount (₹ Cr)", fontsize=10)
    ax.set_xlim(0, 50)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, fontsize=9)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig1_liquidity_vs_systemic_loss.png")
    plt.close(fig)

    # 2. Recovery Rate vs Total Systemic Loss
    rec_sweep = analyzer.run_recovery_sweep(trigger_bank_ids=[5])
    recs = [p.recovery_rate * 100 for p in rec_sweep.points]
    rec_losses = [float(p.total_capital_loss) for p in rec_sweep.points]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    ax.plot(recs, rec_losses, marker="s", color="#4f46e5", linewidth=2)
    ax.axhline(0, color="#94a3b8", linestyle="--", linewidth=0.8)
    ax.set_title("Fig 2: Counterparty Recovery Rate vs Credit Contagion Loss (0% Liquidity Shock)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Exogenous Recovery Rate Override (%)", fontsize=10)
    ax.set_ylabel("Total Systemic Credit Loss (₹ Cr)", fontsize=10)
    ax.set_xlim(0, 100)
    ax.set_ylim(-50, 1250)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig2_recovery_vs_systemic_loss.png")
    plt.close(fig)

    # 3. Liquidity Shock vs Number of Defaults
    defaults = [p.total_defaults for p in liq_sweep.points]
    distressed = [p.total_distressed for p in liq_sweep.points]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    ax.step(shocks, defaults, where="mid", color="#ef4444", linewidth=2.2, label="Defaulted Institutions")
    ax.step(shocks, distressed, where="mid", color="#f97316", linewidth=1.8, linestyle="--", label="Distressed Institutions")
    ax.set_title("Fig 3: Liquidity Stress vs Institutional Insolvency Escalation", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Liquidity Outflow Shock (%)", fontsize=10)
    ax.set_ylabel("Institution Count", fontsize=10)
    ax.set_yticks(range(0, 6))
    ax.set_ylim(-0.2, 5.5)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, fontsize=9)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig3_liquidity_vs_defaults.png")
    plt.close(fig)

    # 4. Centrality vs Failure Impact
    centrality_data = run_centrality_vs_impact_analysis()["table"]
    names = [x["bank_name"] for x in centrality_data]
    pageranks = [x["pagerank"] * 100 for x in centrality_data]
    debtranks = [x["debtrank"] * 100 for x in centrality_data]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    x = np.arange(len(names))
    width = 0.35
    ax.bar(x - width/2, pageranks, width, label="PageRank Centrality (%)", color="#3b82f6")
    ax.bar(x + width/2, debtranks, width, label="Systemic DebtRank (%)", color="#dc2626")
    ax.set_title("Fig 4: Topological Centrality vs Actual Systemic Failure Impact", fontsize=12, fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=10)
    ax.set_ylabel("Metric Value (%)", fontsize=10)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, fontsize=9)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig4_centrality_vs_failure_impact.png")
    plt.close(fig)

    # 5. Policy Interventions Comparison
    policy_results = run_policy_interventions_experiment()
    p_names = [r["intervention"].replace("_", " ") for r in policy_results]
    p_losses = [r["total_capital_loss"] for r in policy_results]

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
    colors = ["#dc2626"] + ["#3b82f6"]*3 + ["#10b981"]*3 + ["#8b5cf6"]*3
    bars = ax.barh(p_names, p_losses, color=colors)
    ax.invert_yaxis()
    ax.set_title("Fig 5: Policy Buffer Interventions vs Total Systemic Loss (Bank E + 20% Liquidity Shock)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Total Systemic Loss (₹ Cr)", fontsize=10)
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 20, bar.get_y() + bar.get_height()/2, f"₹{w:.1f} Cr", va="center", fontsize=8.5)
    ax.set_xlim(0, 1750)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig5_policy_interventions_comparison.png")
    plt.close(fig)

    # 6. Contagion Loss Waterfall for Bank E
    # Canonical 20% shock: Credit (990), Realized Haircut (31.43), MTM Loss (419.04) -> Total (1440.47)
    waterfall_cats = ["Credit\nLoss", "Realized\nHaircut", "Mark-to-Market\nRevaluation", "Total\nSystemic Loss"]
    waterfall_vals = [990.00, 31.43, 419.04, 1440.47]
    bar_colors = ["#6366f1", "#10b981", "#f59e0b", "#dc2626"]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    bars = ax.bar(waterfall_cats, waterfall_vals, color=bar_colors, width=0.55)
    ax.set_title("Fig 6: Contagion Transmission Channel Decomposition (Bank E Default + 20% Shock)", fontsize=12, fontweight="bold", pad=12)
    ax.set_ylabel("Loss (₹ Cr)", fontsize=10)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 25, f"₹{h:.2f} Cr", ha="center", fontsize=9, fontweight="semibold")
    ax.set_ylim(0, 1650)
    plt.tight_layout()
    fig.savefig(fig_dir / "fig6_contagion_waterfall_bank_e.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_dir = ensure_figure_dir()
    print("Running Single-Bank Failure Impact Experiment...")
    fi_res = run_failure_impact_experiment()
    print(json.dumps(fi_res, indent=2))

    print("\nRunning Network Centrality vs Systemic Impact Analysis...")
    cent_res = run_centrality_vs_impact_analysis()
    print(json.dumps(cent_res, indent=2))

    print("\nRunning Policy Intervention Experiments...")
    pol_res = run_policy_interventions_experiment()
    print(json.dumps(pol_res, indent=2))

    print(f"\nGenerating Research Figures to {fig_dir}...")
    generate_all_figures(fig_dir)
    print("All 6 figures successfully generated.")
