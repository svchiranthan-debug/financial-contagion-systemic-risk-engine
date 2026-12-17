# Mathematical Model Specification: Dual-Channel Financial Contagion Engine

**Project**: Financial Contagion & Systemic Risk Engine  
**Document Version**: 1.0 (Phase 10 Formal Specification)  
**Implementation Source**: `backend/app/engine/contagion.py`, `backend/app/engine/assets.py`, `backend/app/engine/scenarios.py`

---

## 1. Institutional Balance Sheet Representation

Each banking institution $i \in \{1, \dots, N\}$ is characterized by a balance sheet tuple:
$$\mathcal{B}_i = \left(C_i, A_i, L_i, \text{Cash}_i, \text{RWA}_i, \mathbf{a}_i\right)$$

Where:
- $C_i \in \mathbb{R}^+$: Equity Capital (loss-absorbing buffer).
- $A_i \in \mathbb{R}^+$: Total Assets ($A_i = L_i + C_i$).
- $L_i \in \mathbb{R}^+$: Total External Liabilities / Deposits.
- $\text{Cash}_i \in \mathbb{R}^+$: Liquid Cash Reserves.
- $\text{RWA}_i \in \mathbb{R}^+$: Risk-Weighted Assets.
- $\mathbf{a}_i = (A_{i, \text{gov}}, A_{i, \text{corp}}, A_{i, \text{eq}})$: Illiquid Securities Portfolio.

### Asset Class Allocation & Initial Calibration
In the absence of granular regulatory filings, non-cash balance sheet assets are deterministically allocated into 3 asset classes:
$$A_{i, \text{gov}} = 0.50 \times \left(A_i - \text{Cash}_i\right) \quad (\text{Government Bonds})$$
$$A_{i, \text{corp}} = 0.35 \times \left(A_i - \text{Cash}_i\right) \quad (\text{Corporate Bonds})$$
$$A_{i, \text{eq}} = 0.15 \times \left(A_i - \text{Cash}_i\right) \quad (\text{Equities})$$

All prices are initially normalized to $P_{k, 0} = 1.0000$.

---

## 2. Interbank Exposure Graph Topology

The interbank credit market is represented as a directed, weighted multi-graph $\mathcal{G} = (\mathcal{V}, \mathcal{E})$:
- $\mathcal{V} = \{1, 2, \dots, N\}$ represents banking institutions.
- Directed edge $e = (i \to j) \in \mathcal{E}$ represents a loan where institution $i$ is the **Creditor (Lender)** holding an interbank claim on debtor institution $j$ (**Borrower**).
- $E_{ij} \in \mathbb{R}^+$: Exposure amount denominated in INR Crores (₹ Cr).
- $R_{ij} \in [0, 1]$: Contractual recovery rate upon default of borrower $j$.
- $LGD_{ij} = (1 - R_{ij})$: Loss Given Default.

---

## 3. Channel 1: Deterministic Credit Contagion Mechanics

### A. Round-Based Bilateral Default Propagation
Let $\mathcal{D}_r$ be the set of institutions that defaulted up to propagation round $r$.

1. **Initial Exogenous Shock (Round 0)**:
   A designated set of institutions $\mathcal{D}_0 \subset \mathcal{V}$ is set to default status ($C_j \leftarrow 0$).

2. **Counterparty Loss Transmission (Round $r \ge 1$)**:
   For each newly defaulted borrower $j \in \mathcal{D}_{r-1} \setminus \mathcal{D}_{r-2}$, every surviving creditor $i \notin \mathcal{D}_{r-1}$ with exposure $E_{ij}$ absorbs a write-down:
   $$\Delta C_{i, \text{credit}}^{(r)} = \sum_{j \in \mathcal{D}_{r-1} \setminus \mathcal{D}_{r-2}} E_{ij} \times \left(1 - R_{ij}\right)$$

3. **Capital Depletion**:
   $$C_i^{(r)} = \max\left(0, C_i^{(r-1)} - \Delta C_{i, \text{credit}}^{(r)}\right)$$

4. **Solvency Adequacy Evaluation**:
   The post-shock Capital Adequacy Ratio ($\text{CAR}$) is computed against Risk-Weighted Assets:
   $$\text{CAR}_i^{(r)} = \frac{C_i^{(r)}}{\text{RWA}_i}$$

   Institutional solvency status transitions according to regulatory threshold $\tau_{\text{reg}} = 0.0800$ ($8.00\%$):
   $$\text{Status}_i^{(r)} = \begin{cases} \text{DEFAULTED} & \text{if } \text{CAR}_i^{(r)} < \tau_{\text{reg}} \\ \text{DISTRESSED} & \text{if } \tau_{\text{reg}} \le \text{CAR}_i^{(r)} < \text{CAR}_i^{(0)} \\ \text{ACTIVE} & \text{if } \text{CAR}_i^{(r)} = \text{CAR}_i^{(0)} \end{cases}$$

5. **Termination Condition**:
   Propagation halts at round $r^*$ when no new institutional defaults occur: $\mathcal{D}_{r^*} = \mathcal{D}_{r^*-1}$.

---

## 4. Channel 2: Liquidity Stress & Asset Fire-Sale Mechanics

### A. Liquidity Outflow Demand
An exogenous deposit outflow shock $\lambda \in [0, 1]$ generates an immediate liquidity demand:
$$D_i = \lambda \times L_i$$

Cash reserves absorb outflows first:
$$\text{Shortfall}_i = \max\left(0, D_i - \text{Cash}_i\right)$$
$$\text{Cash}_i \leftarrow \max\left(0, \text{Cash}_i - D_i\right)$$

### B. Priority-Based Asset Liquidation
Institutions with $\text{Shortfall}_i > 0$ liquidate securities in strict deterministic order:
$$\text{Priority 1: } \text{GOVERNMENT\_BONDS} \, (h_1 = 2\%) \longrightarrow \text{Priority 2: } \text{CORPORATE\_BONDS} \, (h_2 = 10\%) \longrightarrow \text{Priority 3: } \text{EQUITIES} \, (h_3 = 25\%)$$

To cover a remaining shortfall $\Omega_i$, the gross quantity of asset $k$ sold is:
$$\text{Gross Sold}_{i, k} = \min\left(A_{i, k}, \frac{\Omega_i}{P_k \times (1 - h_k)}\right)$$

- **Cash Proceeds Generated**:
  $$\text{Cash Generated}_{i, k} = \text{Gross Sold}_{i, k} \times P_k \times (1 - h_k)$$
- **Realized Liquidation Haircut Loss**:
  $$\Delta C_{i, \text{realized}} = \sum_k \text{Gross Sold}_{i, k} \times P_k \times h_k$$

### C. Market Price Impact Function
Asset fire-sales by all liquidating banks create market price depression. Let $V_k = \sum_i \text{Gross Sold}_{i, k}$ be aggregate market sales. The price decline is governed by linear market depth $D_k$ with elasticity multiplier $\mu$:
$$\frac{\Delta P_k}{P_k} = \min\left(\gamma_{\text{max}}, \mu \times \alpha_k \times V_k\right)$$
$$P_{k, \text{new}} = P_{k, \text{old}} \times \left(1 - \frac{\Delta P_k}{P_k}\right)$$

Where:
- $\alpha_{\text{gov}} = 1 / 50,000$, $\alpha_{\text{corp}} = 1 / 20,000$, $\alpha_{\text{eq}} = 1 / 10,000$.
- $\gamma_{\text{max}} = 0.7000$ (maximum $70\%$ price crash cap).

### D. System-Wide Mark-to-Market (MTM) Revaluation
All banks holding asset class $k$ suffer balance sheet devaluation on remaining holdings:
$$\Delta C_{i, \text{MTM}} = \sum_k A_{i, k, \text{remaining}} \times \left(P_{k, \text{old}} - P_{k, \text{new}}\right)$$

---

## 5. Systemic Impact & DebtRank Metrics

### A. Total Systemic Loss Accounting Conservation
Total economic capital lost across the financial network strictly reconciles across channels:
$$\Delta C_{\text{sys, total}} = \sum_i \left(\Delta C_{i, \text{credit}} + \Delta C_{i, \text{realized}} + \Delta C_{i, \text{MTM}}\right)$$

### B. Systemic DebtRank Score
DebtRank quantifies the fraction of total banking system capital destroyed or placed under distress by a trigger event:
$$\text{DebtRank} = \frac{\Delta C_{\text{sys, total}}}{\sum_{i=1}^N C_i^{(0)}} \in [0, 1]$$
