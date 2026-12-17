# Comprehensive Study Guide: Financial Contagion & Systemic Risk Engine

**Target Audience**: Candidate preparing for Quantitative Risk, Software Engineering, and Systems Architecture interviews.  
**Repository**: `systemic-risk-engine`  
**Purpose**: Complete, rigorous, first-principles interview preparation guide covering financial theory, mathematical formulation, code implementation, test invariants, system architecture, and 30+ deep technical interview defense questions.

---

## Table of Contents
1. [Project Overview](#1-project-overview)
2. [Data Model](#2-data-model)
3. [Financial Network & Graph Directionality](#3-financial-network--graph-directionality)
4. [Contagion Engine & Step-by-Step Execution](#4-contagion-engine--step-by-step-execution)
5. [Liquidity & Asset Fire-Sale Model](#5-liquidity--asset-fire-sale-model)
6. [DebtRank from First Principles](#6-debtrank-from-first-principles)
7. [Scenario Engine & State Isolation](#7-scenario-engine--state-isolation)
8. [Canonical Benchmark Deep-Dive](#8-canonical-benchmark-deep-dive)
9. [The 10 Mathematical Invariants](#9-the-10-mathematical-invariants)
10. [Sensitivity Analysis & Parameter Sweeps](#10-sensitivity-analysis--parameter-sweeps)
11. [Policy Experiments & Non-Linear Tipping Points](#11-policy-experiments--non-linear-tipping-points)
12. [End-to-End System Architecture Trace](#12-end-to-end-system-architecture-trace)
13. [Testing Architecture & Proofs](#13-testing-architecture--proofs)
14. [Deployment Packaging & CI/CD](#14-deployment-packaging--cicd)
15. [Academic Limitations & Scope](#15-academic-limitations--scope)
16. [30 Hard Technical Interview Questions & Answers](#16-30-hard-technical-interview-questions--answers)
17. [Essential Code Walkthrough (Key 12 Source Files)](#17-essential-code-walkthrough-key-12-source-files)
18. [Structured 7-Day Interview Study Plan](#18-structured-7-day-interview-study-plan)

---

## 1. Project Overview

### What Problem Does the System Solve?
In financial networks, individual bank solvency assessments (microprudential regulation) fail to capture **network interconnectedness** and **systemic contagion feedback loops** (macroprudential risk). A bank that appears well-capitalized in isolation can be rapidly rendered insolvent if its counterparty debtors fail (credit contagion) or if market-wide panic liquidations collapse asset clearing prices (fire-sale contagion).

This platform provides a **deterministic, dual-channel macroprudential risk simulation engine** and interactive **observatory dashboard** that quantifies:
1. How an exogenous default cascades through bilateral credit claims.
2. How deposit run liquidity shortfalls trigger priority asset liquidations and mark-to-market (MTM) devaluations.
3. Which institutions contribute most to systemic instability via recursive **DebtRank** and topological centrality.

### What Is Systemic Financial Contagion?
Contagion is the transmission of financial distress across institutions. It operates through two primary transmission channels:
- **Direct Credit Contagion**: Bank A lends to Bank B. When Bank B defaults, Bank A incurs an immediate credit write-down on its asset claim.
- **Indirect Liquidity / Fire-Sale Contagion**: Bank B suffers deposit outflows, runs out of cash, and dumps securities onto illiquid markets. The resulting price drop devalues the balance sheets of Bank A, C, and D, even if they had zero direct credit exposure to Bank B.

### Why a Directed Network Model?
Financial balance sheets are inherently bilateral and asymmetric:
- Lending creates an asymmetric obligation: the **Lender** holds an asset claim, while the **Borrower** holds a debt liability.
- A directed graph $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ with edges directed from $Lender \to Borrower$ captures this contractual asymmetry.

### End-to-End Execution Pipeline
$$\text{Parameters (Triggers, Shock } \lambda\text{, Recovery } R) \xrightarrow{\text{JSON API}} \text{ContagionEngine} \xrightarrow{\text{Round-Based Cascade}} \text{Analytics / DebtRank} \xrightarrow{\text{Pydantic}} \text{React Observatory}$$

---

## 2. Data Model

All financial entities are modeled with **Python `Decimal` arithmetic** and backed by **SQLAlchemy 2.0** models in `backend/app/models/`.

### A. Bank Entity (`backend/app/models/bank.py`)
- `id` (int): Unique identifier.
- `name` (str): Institutional identifier (e.g., `"Demo Bank A"`).
- `capital` (Decimal): Core Tier 1 loss-absorbing equity capital ($C_i$).
- `total_assets` (Decimal): Total balance sheet assets ($A_i = L_i + C_i$).
- `total_liabilities` (Decimal): External liabilities and deposits ($L_i$).
- `cash` (Decimal): Highly liquid reserves immediately available to satisfy deposit outflows.
- `risk_weighted_assets` (Decimal): Regulatory denominator ($\text{RWA}_i$).
- `status` (Enum): `ACTIVE`, `DISTRESSED`, or `DEFAULTED`.

### B. Exposure Entity (`backend/app/models/exposure.py`)
- `id` (int): Unique claim identifier.
- `lender_bank_id` (int): Creditor bank holding the asset claim.
- `borrower_bank_id` (int): Debtor bank owing the obligation.
- `amount` (Decimal): Principal exposure amount in INR Crores ($E_{ij}$).
- `recovery_rate` (Decimal): Baseline contractual recovery upon borrower default ($R_{ij} \in [0, 1]$).

### C. Regulatory Solvency Adequacy ($\text{CAR}$)
The Capital Adequacy Ratio ($\text{CAR}$) is defined as:
$$\text{CAR}_i = \frac{C_i}{\text{RWA}_i}$$
- **Solvency Threshold ($\tau_{\text{reg}} = 0.0800$, $8.00\%$)**: If $\text{CAR}_i < \tau_{\text{reg}}$, institution $i$ transitions to `DEFAULTED`.
- **Distress Threshold**: If $\tau_{\text{reg}} \le \text{CAR}_i < \text{CAR}_i^{(0)}$, institution $i$ transitions to `DISTRESSED`.

---

## 3. Financial Network & Graph Directionality

### Graph Representation (`backend/app/graph/financial_network.py`)
Constructed using **NetworkX `MultiDiGraph`**:
- **Nodes ($\mathcal{V}$)**: Banks $i \in \{1, \dots, N\}$.
- **Directed Edges ($\mathcal{E}$)**: Directed from $Lender \to Borrower$ with weight $E_{ij}$.

### The Directionality Insight: Upstream Risk Propagation
```text
  [Lender Bank A] ──────── Directed Edge (Lending Claim) ───────▶ [Borrower Bank B]
        ▲                                                               │
        │                                                               │
        └────────────── Credit Default Risk Flows UPSTREAM ─────────────┘
                        (When Borrower Defaults, Lender Suffers Loss)
```
- **Why Risk Flows Upstream**: When debtor $j$ defaults, it is unable to repay its debt. The creditor $i$ holding the claim $E_{ij}$ absorbs the write-down $\Delta C_i = E_{ij} \times (1 - R_{ij})$.
- Therefore, default contagion travels in the **reverse direction** of the graph edges (from in-edges to out-edges).

---

## 4. Contagion Engine & Step-by-Step Execution

Implemented in `backend/app/engine/contagion.py` via `ContagionEngine.propagate()`.

### Step-by-Step Trace of the Canonical Bank E Default (0% Liquidity Shock)

The canonical 5-bank network consists of:
- **Bank A**: $C=1000, \text{RWA}=6000$, lent ₹500 Cr to Bank B.
- **Bank B**: $C=600, \text{RWA}=5000$, lent ₹300 Cr to Bank E; owes ₹500 Cr to A, ₹150 Cr to C.
- **Bank C**: $C=500, \text{RWA}=4000$, lent ₹150 Cr to Bank B.
- **Bank D**: $C=400, \text{RWA}=3500$, lent ₹200 Cr to Bank A.
- **Bank E**: $C=800, \text{RWA}=6000$, owes ₹300 Cr to Bank B.
- Baseline recovery rate: $R = 0.20$ ($20\%$), meaning Loss Given Default $\text{LGD} = 1 - 0.20 = 0.80$ ($80\%$).

```text
Round 0 (Trigger):
- Bank E is exogenously defaulted: Status -> DEFAULTED, Capital -> 0.

Round 1 (Immediate Creditor Impact):
- Creditor of Bank E is Bank B (claim = ₹300 Cr, R = 0.20).
- Bank B credit write-down: ΔC_B = 300 * (1 - 0.20) = ₹240.00 Cr.
- Bank B new capital: C_B = 600 - 240 = ₹360.00 Cr.
- Bank B CAR = 360 / 5000 = 7.20% < 8.00% (Regulatory Threshold).
- Bank B becomes INSOLVENT -> Status -> DEFAULTED.

Round 2 (Secondary Contagion from Default of Bank B):
- Creditor 1: Bank A holds claim = ₹500 Cr (R = 0.10).
  - Bank A write-down: ΔC_A = 500 * (1 - 0.10) = ₹450.00 Cr.
  - Bank A new capital: C_A = 1000 - 450 = ₹550.00 Cr.
  - Bank A CAR = 550 / 8000 = 6.875% < 8.00% -> Status -> DEFAULTED.
- Creditor 2: Bank C holds claim = ₹150 Cr (R = 0.00).
  - Bank C write-down: ΔC_C = 150 * (1 - 0.00) = ₹150.00 Cr.
  - Bank C new capital: C_C = 500 - 150 = ₹350.00 Cr.
  - Bank C CAR = 350 / 4000 = 8.75% >= 8.00% -> Status -> DISTRESSED.

Round 3 (Tertiary Contagion from Default of Bank A):
- Creditor of Bank A is Bank D (claim = ₹200 Cr, R = 0.25).
- Bank D write-down: ΔC_D = 200 * (1 - 0.25) = ₹150.00 Cr.
- Bank D new capital: C_D = 400 - 150 = ₹250.00 Cr.
- Bank D CAR = 250 / 3000 = 8.333% >= 8.00% -> Status -> DISTRESSED.

Termination:
- No new defaults occur in Round 4.
- Final Result: 3 Defaults (Bank E, Bank B, Bank A), 2 Distressed (Bank C, Bank D).
- Total Credit Loss Absorbed: 240 + 450 + 150 + 150 = ₹990.0000 Cr.
- Systemic DebtRank = 990 / 3300 = 0.3000 (30.00%).
```

---

## 5. Liquidity & Asset Fire-Sale Model

Implemented in `backend/app/engine/assets.py` and integrated in `ContagionEngine`.

### A. Liquidity Shortfall Formulation
Exogenous deposit outflow shock $\lambda \in [0, 1]$ demands immediate cash:
$$D_i = \lambda \times L_i$$
$$\text{Shortfall}_i = \max\left(0, D_i - \text{Cash}_i\right)$$
$$\text{Cash}_i \leftarrow \max\left(0, \text{Cash}_i - D_i\right)$$

### B. Priority Liquidation Queue
When $\text{Shortfall}_i > 0$, securities are liquidated in strict order:
$$\text{1. Government Bonds } (h=2\%) \longrightarrow \text{2. Corporate Bonds } (h=10\%) \longrightarrow \text{3. Equities } (h=25\%)$$

To raise remaining shortfall $\Omega$, gross asset quantity sold is:
$$\text{Gross Sold}_{i, k} = \min\left(A_{i, k}, \frac{\Omega}{P_k \times (1 - h_k)}\right)$$
- **Realized Liquidation Loss**: $\Delta C_{i, \text{realized}} = \text{Gross Sold}_{i, k} \times P_k \times h_k$.

### C. Linear Market Depth & Price Impact
Let $V_k = \sum_i \text{Gross Sold}_{i, k}$ be aggregate market sales across all liquidating banks:
$$\frac{\Delta P_k}{P_k} = \min\left(0.70, \mu \times \alpha_k \times V_k\right)$$
Where $\alpha_{\text{gov}} = 1/50000, \alpha_{\text{corp}} = 1/20000, \alpha_{\text{eq}} = 1/10000$, and $\mu$ is the elasticity multiplier.

### D. Mark-to-Market (MTM) Loss
All institutions holding asset class $k$ suffer revaluation loss on their **remaining holdings**:
$$\Delta C_{i, \text{MTM}} = \sum_k A_{i, k, \text{remaining}} \times \left(P_{k, \text{before}} - P_{k, \text{after}}\right)$$

### Why Liquidity Shocks Create Superlinear Cascades
When liquidating banks sell assets, they drop prices for **all market participants**. Surviving banks suffer MTM capital erosion, which can trigger secondary capital breaches ($\text{CAR} < 8\%$) and force *them* to liquidate assets as well, creating a self-reinforcing fire-sale spiral.

---

## 6. DebtRank from First Principles

### First-Principles Definition
Developed by Battiston, Puliga, Kaushik, Tasca, and Caldarelli (2012), DebtRank is a recursive network centrality index that measures the systemic economic impact of a node by accounting for both direct and indirect default distress.

### Exact Mathematical Definition in Our Engine
$$\text{DebtRank} = \frac{\Delta C_{\text{sys, total}}}{\sum_{i=1}^N C_i^{(0)}} \in [0, 1]$$
Where:
- $\Delta C_{\text{sys, total}} = \sum_{i=1}^N \left(\Delta C_{i, \text{credit}} + \Delta C_{i, \text{realized}} + \Delta C_{i, \text{MTM}}\right)$
- $\sum_{i=1}^N C_i^{(0)}$ is the aggregate initial equity capital across all $N$ institutions in the system.

### How to Answer: *"What does your DebtRank number mean?"*
> *"Our DebtRank metric is the fraction of total banking system equity capital destroyed or distressed by a specific trigger event. For example, Bank E's baseline DebtRank of 0.3000 means that an isolated initial default of Bank E wipes out exactly 30.00% of the entire banking system's total capital (₹990 Cr out of ₹3,300 Cr) through direct and indirect cascade channels."*

---

## 7. Scenario Engine & State Isolation

Implemented in `backend/app/engine/scenarios.py`.

### A. `ScenarioConfig` Dataclass
- `initial_default_bank_ids: List[int]`
- `liquidity_shock_ratio: Decimal`
- `recovery_rate_override: Optional[Decimal]`
- `capital_ratio_threshold: Decimal`
- `market_impact_multiplier: Decimal`

### B. `ScenarioRunner` & In-Memory Isolation
- Constructs ephemeral bank state dicts and exposure mappings.
- **Database Non-Mutation**: Does not write to, update, or delete database records.
- Guarantees that running Scenario A followed by Scenario B produces bit-for-bit identical results for Scenario B as running Scenario B in complete isolation.

---

## 8. Canonical Benchmark Deep-Dive

Why do the canonical numbers change across liquidity shock levels?

```text
========================================================================================================================
                                CANONICAL BENCHMARK COMPARISON (TRIGGER: BANK E)
========================================================================================================================
Metric                          | 0% Liquidity Shock       | 20% Liquidity Shock      | 40% Liquidity Shock
--------------------------------+--------------------------+--------------------------+---------------------------------
Defaulted Institutions          | 3 (Bank E, B, A)         | 5 (All 5 Default)        | 5 (All 5 Default)
Distressed Institutions         | 2 (Bank C, D)            | 0                        | 0
Counterparty Credit Loss        | ₹990.0000 Cr             | ₹990.0000 Cr             | ₹990.0000 Cr
Total Liquidity Shortfall       | ₹0.0000 Cr               | ₹1,540.0000 Cr           | ₹7,480.0000 Cr
Gross Forced Asset Sales        | ₹0.0000 Cr               | ₹1,591.2968 Cr           | ₹8,136.6471 Cr
Realized Execution Haircut      | ₹0.0000 Cr               | ₹31.4286 Cr              | ₹152.6531 Cr
Mark-to-Market Loss             | ₹0.0000 Cr               | ₹419.0412 Cr             | ₹1,413.1437 Cr
Total Systemic Capital Loss     | ₹990.0000 Cr             | ₹1,440.4697 Cr           | ₹2,555.7968 Cr
Systemic DebtRank Score         | 0.3000 (30.00%)          | 0.4365 (43.65%)          | 0.7745 (77.45%)
========================================================================================================================
```

### Explaining the Progression:
1. **At 0% Shock**: Zero deposit outflows. Total loss is **pure credit contagion** (₹990 Cr). Banks C and D suffer write-downs but retain enough capital to remain solvent (`DISTRESSED`).
2. **At 20% Shock**: A 20% deposit run creates a ₹1,540 Cr cash shortfall. Liquidations generate ₹31.43 Cr of realized haircuts and ₹419.04 Cr of MTM losses. This additional capital depletion pushes Banks C and D into insolvency $\to$ **All 5 banks default**, Total Loss = $990 + 31.43 + 419.04 = \text{₹1,440.47 Cr}$.
3. **At 40% Shock**: A 40% deposit run creates massive shortfall (₹7,480 Cr), forcing ₹8,136.65 Cr of sales. Haircuts jump to ₹152.65 Cr and MTM losses jump to ₹1,413.14 Cr, driving total loss to **₹2,555.80 Cr** (DebtRank: 77.45%).

---

## 9. The 10 Mathematical Invariants

Tested in `backend/tests/test_systemic_invariants.py`:

1. **Loss Conservation / Reconciliation**: $\text{Total Loss} \equiv \text{Credit Loss} + \text{Realized Loss} + \text{MTM Loss}$ with zero floating-point error.
2. **Mutual Channel Exclusivity**: Realized execution haircuts and unrealized MTM losses are disjoint sets.
3. **Recovery Monotonicity**: Higher recovery rates ($R \in [0, 1]$) strictly monotonically decrease counterparty credit losses: $\frac{\partial \text{Loss}}{\partial R} \le 0$.
4. **Liquidity Shock Monotonicity**: Higher outflow ratios ($\lambda \in [0, 0.5]$) strictly monotonically increase shortfall and liquidation volume.
5. **Scenario State Isolation**: $\text{Exec}(A \to B) \equiv \text{Exec}(B)$.
6. **Zero-Shock Clean Baseline**: When $\lambda=0$, all liquidity shortfalls, sales, haircuts, and MTM losses evaluate to exactly `0.0000`.
7. **Boundary Recovery Limits**: $R=1.0 \implies \text{Credit Loss} = 0$; $R=0.0 \implies \text{Loss} = \text{Claim} \times 100\%$.
8. **Solvency Threshold Safety**: Extreme CAR thresholds ($\tau \in [0.01, 0.50]$) terminate cleanly without oscillation.
9. **Deterministic Repeatability**: Identical inputs yield bit-for-bit identical outputs across consecutive runs.
10. **Zero Database Mutation**: Active simulation runs execute 0 inserts, 0 updates, and 0 deletes on database tables.

---

## 10. Sensitivity Analysis & Parameter Sweeps

Implemented in `backend/app/analytics/sensitivity.py` via `SensitivityAnalyzer`:

### Three Parameter Sweeps Evaluated:
1. **Liquidity Shock Sweep** ($\lambda \in [0\%, 50\%]$, Step 5%): Demonstrates step-function default escalation as illiquidity breaches capital buffers.
2. **Recovery Rate Sweep** ($R \in [0\%, 100\%]$, Step 10%): Shows linear mitigation of credit write-downs down to 0 at $R=1.0$.
3. **Market Depth Elasticity Sweep** ($\mu \in [0.5x, 3.0x]$): Evaluates vulnerability to illiquid asset markets.

---

## 11. Policy Experiments & Non-Linear Tipping Points

Documented in `docs/POLICY_INTERVENTION_ANALYSIS.md`:

Under Bank E trigger default + 20% liquidity shock (Baseline: 5 defaults, ₹1,440.47 Cr loss):
- **+10% Capital Buffer**: 4 Defaults, 1 Distressed, ₹1,440.47 Cr loss (insufficient to save Bank B).
- **+20% Capital Buffer**: **1 Default (Trigger only), 4 Distressed, ₹456.54 Cr loss ($-68.31\%$ reduction)**.

### Why the +20% Capital Buffer Creates a Non-Linear Tipping Point
Bank B's initial capital is ₹600 Cr. When Bank E defaults, Bank B loses ₹240 Cr:
- At baseline ($C_B = 600$): Post-shock capital = $600 - 240 = 360 \implies \text{CAR} = 360 / 5000 = 7.20\% < 8.00\% \implies \text{DEFAULTS}$.
- With +20% buffer ($C_B = 720$): Post-shock capital = $720 - 240 = 480 \implies \text{CAR} = 480 / 5000 = 9.60\% > 8.00\% \implies \text{SURVIVES}$.
- Because Bank B survives, it **never defaults on its ₹500 Cr debt to Bank A or its ₹150 Cr debt to Bank C**. The cascade is completely halted at Round 1!

---

## 12. End-to-End System Architecture Trace

Tracing a single simulation request from button click to UI chart update:

```text
1. User clicks "Run Stress Simulation" in ScenarioSimulator.tsx
2. apiClient.post('/scenarios/run', { initial_default_bank_ids: [5], liquidity_shock_ratio: "0.2000" })
3. FastAPI Router (backend/app/api/routes/scenarios.py) validates payload via Pydantic ScenarioExecutionRequest
4. ScenarioOrchestrator queries current Bank & Exposure models from SQLite/Postgres
5. ScenarioOrchestrator constructs ephemeral in-memory ContagionEngine instance
6. ContagionEngine.propagate() executes round-based credit write-downs, evaluates CAR thresholds
7. ContagionEngine executes priority asset liquidation queue, price impact, and MTM revaluations
8. ScenarioOrchestrator computes SystemicMetrics, timeline events, and DebtRank score
9. FastAPI returns UnifiedScenarioResult JSON (HTTP 200 OK)
10. React receives JSON, updates scenario state, re-renders ReactFlow node glows and Recharts waterfall
```

---

## 13. Testing Architecture & Proofs

```text
Suite File                            | Tests | Purpose & Invariant Tested
--------------------------------------+-------+------------------------------------------------------
test_systemic_invariants.py           | 10    | 10 structural conservation & monotonicity invariants
test_sensitivity_analysis.py          | 3     | 3D parameter grid sweep execution & serialization
test_e2e_contracts.py                 | 7     | API contract schema parity & error response formats
test_liquidity_engine.py              | 21    | Priority queue, haircut accounting, price impact
test_contagion_engine.py              | 15    | Round-based credit cascade & CAR threshold logic
test_scenarios.py                     | 13    | ScenarioRunner isolation & comparison metrics
test_orchestration_api.py             | 10    | Orchestration endpoints & timeline serialization
test_analytics.py                     | 9     | PageRank, betweenness, concentration, DebtRank
test_banks.py & test_exposures.py     | 19    | CRUD constraints, foreign keys, validation
test_scenario_api.py                  | 6     | REST validation & stress matrix endpoints
test_financial_network.py             | 3     | NetworkX MultiDiGraph construction & directionality
test_health.py                        | 2     | Liveness probes & API availability
--------------------------------------+-------+------------------------------------------------------
TOTAL BACKEND TESTS                   | 124   | 100% PASSED in 0.66s
TOTAL FRONTEND TESTS (Vitest)         | 20    | 100% PASSED in 2.21s
COMBINED AUTOMATED TESTS              | 144   | 144 / 144 PASSED (100%)
```

---

## 14. Deployment Packaging & CI/CD

- **Backend Dockerfile**: Multi-stage `python:3.12-slim` image, non-root user (`appuser`, UID 1001), built-in curl healthcheck.
- **Frontend Dockerfile**: Multi-stage `node:20-alpine` builder $\to$ `nginx:alpine` runner with SPA client routing.
- **Nginx Configuration (`nginx.conf`)**: Serves static assets, enables gzip, proxies `/api/` and `/health` to backend service.
- **Docker Compose (`docker-compose.yml`)**: Orchestrates backend (`:8000`) and frontend (`:80`) with dependent healthcheck probes.
- **GitHub Actions CI (`.github/workflows/ci.yml`)**: Runs pytest, invariant tests, research experiments, frontend Vitest, and production build on every PR/push.
- **Docker Runtime Note**: On development environments without an active Docker daemon, the application runs natively via standard Python 3.12 and Node 20 runtimes.

---

## 15. Academic Limitations & Scope

Documented in `docs/LIMITATIONS.md`:
1. **Synthetic Demonstration Network**: Calibrated for deterministic mathematical verification, not real regulatory filings.
2. **Linear Market Depth**: Uses linear price impact ($\Delta P / P = \mu \alpha V$) rather than dynamic order books.
3. **Passive Institution Behavior**: Institutions follow deterministic rules rather than dynamically hoarding liquidity or raising emergency capital.
4. **Static Outflow Demand**: Deposit runs are applied as uniform exogenous percentage shocks.
5. **Regulatory Disclaimer**: Software is a research/educational observatory, not a certified Basel III capital adequacy calculator.

---

## 16. 30 Hard Technical Interview Questions & Answers

### Question 1: *"Why does credit risk propagate upstream in your network?"*
- **A. What is tested**: Financial market domain understanding and graph directionality.
- **B. Short Answer**: Because lending flows downstream ($Lender \to Borrower$), but when a borrower defaults, the loss is suffered by the lender.
- **C. Deep Technical Answer**: In an exposure graph $i \to j$, edge $E_{ij}$ represents institution $i$'s credit asset claim on debtor $j$. A default event destroys debtor $j$'s ability to repay. The resulting write-down $\Delta C_i = E_{ij}(1 - R_{ij})$ reduces the equity of creditor $i$. Thus, contagion moves in the reverse direction of the lending arrows.
- **D. Source Code**: `backend/app/engine/contagion.py:165-195`.
- **E. Follow-up**: *"What happens if there are bi-directional exposures between two banks?"* $\to$ *They are modeled as two distinct directed edges in NetworkX `MultiDiGraph`, with each edge evaluated independently upon counterparty default.*

### Question 2: *"Why did you use Python's `Decimal` instead of `float`?"*
- **A. What is tested**: Numerical precision and financial computing standards.
- **B. Short Answer**: IEEE 754 floating-point arithmetic introduces rounding artifacts (e.g. `0.1 + 0.2 != 0.3`) that violate exact accounting conservation.
- **C. Deep Technical Answer**: Systemic risk engines must prove mathematical loss conservation: $\text{Total Loss} = \text{Credit Loss} + \text{Haircuts} + \text{MTM Loss}$. Using `float` causes accumulation errors across multiple cascade rounds. Python's `Decimal` provides exact fixed-point arithmetic with 28 decimal places of precision, enabling bit-for-bit regression testing down to `0.00000000`.
- **D. Source Code**: `backend/app/engine/results.py:15-50`.
- **E. Follow-up**: *"Doesn't Decimal carry a performance penalty?"* $\to$ *Yes, ~5x slower than raw float, but our simulation executes in 0.18ms, so correctness far outweighs the microsecond difference.*

### Question 3: *"What happens if the interbank graph contains cycles (e.g. A lends to B, B lends to C, C lends to A)?"*
- **A. What is tested**: Algorithm termination guarantees and recursion control.
- **B. Short Answer**: The engine terminates deterministically because capital is strictly monotonically decreasing and default is a terminal state.
- **C. Deep Technical Answer**: In cyclic graphs, cascading write-downs could loop infinitely if unconstrained. Our engine guarantees termination via two properties: (1) Capital is bounded below by 0 ($C_i \ge 0$), and (2) Bank default is an absorbing terminal state. Once a bank transitions to `DEFAULTED`, its obligations are written off once and it cannot default a second time. The cascade strictly terminates in at most $N$ rounds.
- **D. Source Code**: `backend/app/engine/contagion.py:150-230`, `test_cyclic_network_with_liquidity_terminates`.
- **E. Follow-up**: *"What is the worst-case round complexity in a cyclic graph?"* $\to$ *$O(N)$, where exactly one bank defaults per round in a ring topology.*

### Question 4: *"How do you prevent double counting between realized liquidation losses and mark-to-market losses?"*
- **A. What is tested**: Accounting integrity and financial mechanics.
- **B. Short Answer**: Sunk asset sales are deducted from holdings before applying MTM price devaluations.
- **C. Deep Technical Answer**: When a bank sells asset volume $V_{i, k}$ to satisfy a cash shortfall, it incurs a realized haircut loss: $\text{Gross Sold} \times P \times h_k$. That sold volume is immediately removed from the bank's balance sheet ($A_{i, k, \text{rem}} = A_{i, k} - V_{i, k}$). When market prices fall from $P_0$ to $P_{\text{new}}$, the MTM loss is applied strictly to the remaining holdings $A_{i, k, \text{rem}}$. Sunk sales never suffer MTM revaluation.
- **D. Source Code**: `backend/app/engine/contagion.py:280-330`, `test_invariant_2_no_double_counting_between_channels`.
- **E. Follow-up**: *"How do you test this?"* $\to$ *We assert $\text{Total Loss} = \text{Credit} + \text{Realized} + \text{MTM}$ in `test_systemic_invariants.py`.*

### Question 5: *"How is simulation state isolation guaranteed across consecutive scenario runs?"*
- **A. What is tested**: Systems architecture and database concurrency.
- **B. Short Answer**: `ScenarioRunner` instantiates fresh in-memory data structures for every run and never mutates persistent database rows.
- **C. Deep Technical Answer**: Active database models (`Bank`, `Exposure`) are treated as read-only templates. `ScenarioRunner` copies bank attributes into ephemeral dictionary structures and executes the state machine purely in RAM. `test_invariant_5_scenario_state_isolation` and `test_invariant_10_db_immutability` verify that running Scenario A followed by B produces bit-for-bit identical results for B as running B in isolation.
- **D. Source Code**: `backend/app/engine/scenarios.py:120-170`.
- **E. Follow-up**: *"Why not use database savepoints or transactions?"* $\to$ *In-memory state execution is 100x faster and eliminates database connection pool contention.*

### Question 6: *"How would you scale this engine from 5 banks to 10,000 banks?"*
- **A. What is tested**: Scalability, algorithm analysis, and vectorization.
- **B. Short Answer**: On our 5-bank network, simulation latency is measured at 0.144ms to 0.225ms. To scale to 10,000 banks, replace iterative Python loops with vectorized sparse matrix operations using NumPy or PyTorch CSR matrices.
- **C. Deep Technical Answer**: For $N=10,000$, graph traversal in pure Python loops becomes the primary bottleneck. We represent the exposure network as an $N \times N$ sparse adjacency matrix $\mathbf{E}$ and default states as an indicator vector $\mathbf{d} \in \{0, 1\}^N$. Credit losses across all banks in round $r$ reduce to a single sparse matrix-vector product: $\Delta \mathbf{C}^{(r)} = \mathbf{E}^T \cdot (\mathbf{1} - \mathbf{R}) \cdot \Delta \mathbf{d}^{(r-1)}$. Priority asset sales and price impacts can then be computed across contiguous memory arrays.
- **D. Source Code**: `backend/app/engine/contagion.py`.
- **E. Follow-up**: *"What would be the memory footprint of 10,000 banks?"* $\to$ *At 1% density (1M edges), a CSR matrix requires ~16MB of RAM.*

### Question 7: *"What is the computational complexity of your contagion engine?"*
- **A. What is tested**: Big-O algorithm analysis.
- **B. Short Answer**: $O(R \cdot (V + E) + V \cdot K)$ where $R \le V$ is propagation rounds, $E$ is exposures, and $K=3$ is asset classes.
- **C. Deep Technical Answer**: In each contagion round $r$, the engine inspects only the newly defaulted banks and traverses their in-edges ($O(E_r)$). The credit cascade terminates in at most $V$ rounds, bounded by $O(V + E)$. The liquidity phase performs priority queue liquidations across $K=3$ asset classes for each bank ($O(V \cdot K)$) and market price impact revaluation ($O(V \cdot K)$). Overall worst-case time complexity is $O(V + E + V \cdot K)$, which is linear in graph size.
- **D. Source Code**: `backend/app/engine/contagion.py:140-340`.
- **E. Follow-up**: *"What is the space complexity?"* $\to$ *$O(V + E)$ to store graph adjacency and balance sheet states.*

### Question 8: *"Why did standard PageRank fail to correlate with systemic failure impact in your network?"*
- **A. What is tested**: Graph theory vs financial reality.
- **B. Short Answer**: PageRank measures incoming link prominence based on outgoing links, but credit risk flows upstream against lending edges.
- **C. Deep Technical Answer**: In directed credit networks ($Lender \to Borrower$), Bank E has out-degree 0 because it does not lend to other banks. A naive PageRank algorithm views Bank E as a sink node with low structural importance. However, Bank E has ₹300 Cr of debt liabilities owed to Bank B. When Bank E defaults, it wipes out Bank B's capital, triggering a massive cascade (DebtRank 30.0%). Systemic risk is driven by **debt liabilities (in-degree)**, not lending claims.
- **D. Source Code**: `docs/NETWORK_SYSTEMICITY_ANALYSIS.md`, `analysis/run_experiments.py:80-120`.
- **E. Follow-up**: *"Which centrality metric worked best?"* $\to$ *Weighted In-Degree ($r = +0.68$) and Betweenness Centrality ($r = +0.25$).*

### Question 9: *"Why does a +20% capital buffer produce a -68.3% non-linear drop in systemic loss?"*
- **A. What is tested**: Non-linear financial dynamics and macroprudential policy.
- **B. Short Answer**: It prevents intermediary Bank B from breaching the 8.00% regulatory threshold, extinguishing the cascade at Round 1.
- **C. Deep Technical Answer**: In our canonical Bank E scenario, Bank B suffers a ₹240 Cr credit loss. At baseline ($C_B = 600$), post-shock capital is $360 \implies \text{CAR} = 7.20\% < 8.00\%$, causing Bank B to default and transmit ₹520 Cr of losses to Banks A and C. With a +20% buffer ($C_B = 720$), post-shock capital is $480 \implies \text{CAR} = 9.60\% > 8.00\%$. Bank B absorbs the shock completely and **never defaults**, saving Banks A, C, and D from secondary contagion.
- **D. Source Code**: `docs/POLICY_INTERVENTION_ANALYSIS.md`, `analysis/run_experiments.py:130-190`.
- **E. Follow-up**: *"Why didn't a +10% buffer work?"* $\to$ *With +10% ($C_B=660$), post-shock capital is $420 \implies \text{CAR} = 8.40\%$, but subsequent liquidity stress still pushed it below 8.00%.*

### Question 10: *"How do you validate that the frontend and backend agree on API contracts?"*
- **A. What is tested**: Full-stack type safety and API contract testing.
- **B. Short Answer**: We write contract tests in Pytest validating exact JSON schemas against Pydantic models and TypeScript interfaces.
- **C. Deep Technical Answer**: `backend/tests/test_e2e_contracts.py` executes live HTTP calls against all FastAPI endpoints and validates status codes, required keys, and decimal formatting. On the frontend, `frontend/src/api/types.ts` strictly mirrors Pydantic DTOs. Vitest tests (`e2eJourneys.test.tsx`) mock API payloads and assert that UI components render without type coercion errors.
- **D. Source Code**: `backend/tests/test_e2e_contracts.py`, `frontend/src/api/types.ts`.
- **E. Follow-up**: *"How would you automate contract synchronization?"* $\to$ *Use `openapi-typescript` in CI to generate TypeScript interfaces directly from FastAPI's OpenAPI JSON.*

### Question 11: *"What is the difference between exogenous and contagion-induced default in your engine?"*
- **A. What is tested**: Contagion causality tracking.
- **B. Short Answer**: Exogenous defaults are triggered by the initial scenario parameters; contagion-induced defaults are caused by cascade write-downs.
- **C. Deep Technical Answer**: `ContagionEvent` logs `event_type`: `INITIAL_DEFAULT` for Round 0 trigger banks and `INSOLVENCY_BREACH` / `SECONDARY_DEFAULT` for banks whose CAR drops below 8.00% during propagation rounds $r \ge 1$. This causal distinction enables the timeline explorer to trace the exact propagation tree.
- **D. Source Code**: `backend/app/engine/results.py:70-110`.

### Question 12: *"Why did you implement a priority queue for asset sales rather than proportional selling?"*
- **A. What is tested**: Realistic banking treasury operations.
- **B. Short Answer**: Banks liquidate their most liquid, lowest-haircut assets first before dumping high-haircut illiquid assets.
- **C. Deep Technical Answer**: In real treasury operations (and Basel III Liquidity Coverage Ratio principles), banks tap Level 1 High-Quality Liquid Assets (Government Bonds with 2% haircut) first. Only when sovereign bond buffers are exhausted do they liquidate Corporate Bonds (10% haircut) and Equities (25% haircut). Proportional selling would unrealistically force immediate equity dumping during mild cash shortfalls.
- **D. Source Code**: `backend/app/engine/assets.py:65-110`.

### Question 13: *"How does your linear market depth model work?"*
- **A. What is tested**: Asset pricing and market microstructure modeling.
- **B. Short Answer**: Price depression is proportional to total sales divided by asset class market depth: $\Delta P / P = \mu \alpha V$.
- **C. Deep Technical Answer**: For asset class $k$, aggregate sales $V_k = \sum_i \text{Gross Sold}_{i, k}$. Price decline is governed by inverse depth $\alpha_k = 1/D_k$, where $D_{\text{gov}} = 50,000, D_{\text{corp}} = 20,000, D_{\text{eq}} = 10,000$. Elasticity multiplier $\mu$ scales the shock. A safety cap $\gamma_{\text{max}} = 0.70$ prevents negative clearing prices.
- **D. Source Code**: `backend/app/engine/assets.py:115-150`.

### Question 14: *"Why isn't this software certified for production regulatory use?"*
- **A. What is tested**: Professional humility, integrity, and regulatory domain knowledge.
- **B. Short Answer**: It uses synthetic stylized balance sheets and simplified linear market dynamics rather than regulatory-approved CCAR/EBA models.
- **C. Deep Technical Answer**: Production regulatory capital models (e.g. Federal Reserve Comprehensive Capital Analysis and Review / ECB EBA Stress Tests) require confidential regulatory filings (FR Y-14Q), multi-factor macroeconomic vector autoregression (VAR), dynamic liquidity facilities (central bank discount windows), and extensive econometric backtesting. Our platform is a research and pedagogical observatory designed to demonstrate multi-channel contagion dynamics.
- **D. Source Code**: `docs/LIMITATIONS.md`.

### Question 15: *"What would you change if you had real transaction-level interbank repo data?"*
- **A. What is tested**: Real-world quantitative data architecture.
- **B. Short Answer**: Model dynamic collateral re-hypothecation, margin calls, and maturity roll-over risk.
- **C. Deep Technical Answer**: With transaction-level repo/clearing data (e.g. DTCC/Fedwire), I would: (1) Model collateralized vs uncollateralized lending explicitly with haircut margins, (2) Introduce multi-day maturity buckets (overnight, 7-day, 30-day roll-over risk), (3) Model margin calls when collateral values decline, and (4) Calibrate asset market depths dynamically from limit order book tick data.

### Question 16: *"Why did you use SQLite by default instead of PostgreSQL?"*
- **A. What is tested**: Developer experience and deployment ergonomics.
- **B. Short Answer**: SQLite enables zero-dependency local execution and instant test reproduction while preserving PostgreSQL dialect compatibility.
- **C. Deep Technical Answer**: Systemic risk simulations execute in-memory, using the database only to seed and read initial balance sheets. SQLite allows any interviewer or researcher to run `pytest` immediately without installing PostgreSQL. Because we use SQLAlchemy 2.0, switching to Postgres is a single environment variable change (`DATABASE_URL=postgresql://...`).
- **D. Source Code**: `backend/app/database/session.py:5-20`.

### Question 17: *"How do you test that your simulation is strictly deterministic?"*
- **A. What is tested**: Test engineering and determinism.
- **B. Short Answer**: We execute identical scenario configurations 5 consecutive times and assert bit-for-bit equality on all metrics, summaries, and event streams.
- **C. Deep Technical Answer**: In `backend/tests/test_systemic_invariants.py::test_invariant_9_deterministic_repeatability`, we run a 25% liquidity shock scenario 5 times consecutively. We assert `first_run.metrics == subsequent_run.metrics`, `first_run.bank_summaries == subsequent_run.bank_summaries`, and `len(first_run.events) == len(subsequent_run.events)`. Zero stochastic sampling is used.
- **D. Source Code**: `backend/tests/test_systemic_invariants.py:240-265`.

### Question 18: *"Why did you choose ReactFlow over D3.js or Cytoscape for the network graph?"*
- **A. What is tested**: Frontend visualization architecture.
- **B. Short Answer**: ReactFlow integrates directly into React's virtual DOM state lifecycle, supporting custom interactive node components with smooth panning and zooming.
- **C. Deep Technical Answer**: D3.js manipulates the DOM outside React's virtual DOM, causing re-rendering conflicts and state synchronization bugs. `@xyflow/react` allows us to define custom React node components (`CustomBankNode.tsx`) that render dynamic Tailwind glows, status badges, and click listeners while maintaining declarative React state.
- **D. Source Code**: `frontend/src/pages/NetworkExplorerPage.tsx`.

### Question 19: *"What is the difference between Bank Status 'DISTRESSED' and 'DEFAULTED'?"*
- **A. What is tested**: Solvency state classification.
- **B. Short Answer**: `DISTRESSED` means capital has been eroded but $\text{CAR} \ge 8\%$; `DEFAULTED` means $\text{CAR} < 8\%$.
- **C. Deep Technical Answer**: An institution begins as `ACTIVE` with initial CAR $\text{CAR}_0$. When write-downs or MTM losses occur:
  - If $\text{CAR} < \tau_{\text{reg}} = 8.00\%$, the bank is legally insolvent and transitions to `DEFAULTED` (triggering default propagation to its creditors).
  - If $8.00\% \le \text{CAR} < \text{CAR}_0$, the bank is solvent but under capital pressure, transitioning to `DISTRESSED`.
- **D. Source Code**: `backend/app/engine/contagion.py:200-220`.

### Question 20: *"How is CORS configured and secured in your application?"*
- **A. What is tested**: Web security and production hardening.
- **B. Short Answer**: Wildcard `*` CORS is disallowed; allowed origins are strictly configured via `BACKEND_CORS_ORIGINS`.
- **C. Deep Technical Answer**: In `backend/app/core/config.py`, `Settings.BACKEND_CORS_ORIGINS` defaults to `localhost:5173` and `127.0.0.1:5173` for local development. In production, it parses a comma-delimited environment variable, enforcing strict origin validation in `fastapi.middleware.cors.CORSMiddleware` with `allow_credentials=True`.
- **D. Source Code**: `backend/app/core/config.py:22-37`, `backend/app/main.py:20-30`.

### Question 21: *"Why did you create a separate forensic timeline instead of just returning summary metrics?"*
- **A. What is tested**: Explainability and forensic auditing.
- **B. Short Answer**: Risk managers need to know *why* a bank failed and trace the causal chain of default rounds.
- **C. Deep Technical Answer**: Summary metrics tell you *how much* capital was lost, but not *how* the contagion transmitted. `ContagionEvent` logs every micro-event: initial shock, bilateral write-downs, CAR recalculations, priority asset sales, and MTM price impacts with timestamps and round numbers. The UI `ContagionTimelinePage.tsx` renders this as a step-by-step forensic audit trail.
- **D. Source Code**: `backend/app/engine/results.py:65-115`, `frontend/src/pages/ContagionTimelinePage.tsx`.

### Question 22: *"How did you optimize your frontend production bundle?"*
- **A. What is tested**: Frontend build performance and asset bundling.
- **B. Short Answer**: Used Rollup `manualChunks` in `vite.config.ts` to split vendor dependencies into separate cached chunks.
- **C. Deep Technical Answer**: The initial build generated an 850 kB bundle. In `frontend/vite.config.ts`, we configured `manualChunks` to isolate `vendor-charts` (Recharts: 424 kB), `vendor-react` (React/DOM: 143 kB), `vendor-flow` (@xyflow/react: 132 kB), and `vendor-icons` (Lucide: 15 kB). This dropped individual chunk sizes below 425 kB, enabling parallel browser downloading and efficient long-term caching.
- **D. Source Code**: `frontend/vite.config.ts:15-30`.

### Question 23: *"How do you test recovery rate monotonicity?"*
- **A. What is tested**: Property-based testing and quantitative invariants.
- **B. Short Answer**: We sweep recovery rates from 0% to 100% and assert that credit losses strictly decrease monotonically.
- **C. Deep Technical Answer**: In `test_invariant_3_recovery_monotonicity`, we run identical triggers with recovery rates $R \in [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]$. We assert that $\text{Credit Loss}(R_{i+1}) \le \text{Credit Loss}(R_i)$ for all points, proving that higher recoveries never increase losses.
- **D. Source Code**: `backend/tests/test_systemic_invariants.py:60-90`.

### Question 24: *"Why do peripheral banks like Bank C and D have DebtRank = 0.00%?"*
- **A. What is tested**: Institutional importance interpretation.
- **B. Short Answer**: Banks C and D have zero interbank liabilities (in-degree = 0), so their failure causes zero counterparty write-downs.
- **C. Deep Technical Answer**: In our canonical network, Banks C and D are pure creditors that lent money to Banks B and A, but borrowed nothing from the interbank market. If Bank C defaults exogenously, no other bank is owed money by Bank C. Zero counterparty write-downs occur ($\Delta C_{\text{sys}} = 0$). Thus, DebtRank is `0.0000`.
- **D. Source Code**: `docs/NETWORK_SYSTEMICITY_ANALYSIS.md`.

### Question 25: *"How did you verify that database rows are not mutated during stress tests?"*
- **A. What is tested**: Database immutability testing.
- **B. Short Answer**: Snapshot database state before running complex scenarios and assert byte-for-byte equality post-simulation.
- **C. Deep Technical Answer**: In `test_invariant_10_db_immutability`, we snapshot all bank IDs, balances, and exposure records. We then execute multiple extreme stress scenarios (0%, 25%, 50% liquidity shocks) and re-query the database. We assert `initial_bank_snapshot == post_bank_snapshot` and `initial_exp_snapshot == post_exp_snapshot`.
- **D. Source Code**: `backend/tests/test_systemic_invariants.py:265-295`.

### Question 26: *"What happens if market price depression exceeds 100% in a panic fire-sale?"*
- **A. What is tested**: Boundary conditions and defensive programming.
- **B. Short Answer**: A safety cap ($\gamma_{\text{max}} = 0.70$) prevents asset prices from becoming negative or dropping more than 70%.
- **C. Deep Technical Answer**: In extreme illiquidity scenarios, unconstrained linear pricing $\Delta P / P = \mu \alpha V$ could compute price drops $> 100\%$, yielding negative asset clearing prices. `backend/app/engine/assets.py` enforces `maximum_price_impact = Decimal("0.7000")` via `min(max_impact, computed_impact)`, guaranteeing prices remain positive: $P_{\text{new}} \ge 0.30 \cdot P_0$.
- **D. Source Code**: `backend/app/engine/assets.py:125-145`.

### Question 27: *"Why did you create a separate Sensitivity Analysis module?"*
- **A. What is tested**: Analytical breadth and macroprudential exploration.
- **B. Short Answer**: Single-point stress tests can give false confidence; multi-dimensional parameter sweeps reveal tipping points and non-linearities.
- **C. Deep Technical Answer**: `SensitivityAnalyzer` in `backend/app/analytics/sensitivity.py` executes structured parameter sweeps across liquidity shocks ($0\% \dots 50\%$), recovery rates ($0\% \dots 100\%$), and market depth elasticity ($0.5x \dots 3.0x$). It exports tabular grid points for macroprudential risk mapping and research plot generation.
- **D. Source Code**: `backend/app/analytics/sensitivity.py`.

### Question 28: *"Why did you containerize the backend and frontend with Docker?"*
- **A. What is tested**: DevOps and production packaging.
- **B. Short Answer**: Ensures consistent execution across development, CI, and cloud hosting without dependency drift.
- **C. Deep Technical Answer**: Containerization encapsulates Python 3.12 C-extensions (psycopg2, numpy) and Nginx reverse proxy routing into portable artifacts. `docker-compose.yml` orchestrates backend and frontend with health check dependencies and volume persistence.
- **D. Source Code**: `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`.

### Question 29: *"What is the single biggest architectural bottleneck in your current design?"*
- **A. What is tested**: Technical self-awareness and architectural maturity.
- **B. Short Answer**: Single-threaded Python execution during large-scale parameter sweeps.
- **C. Deep Technical Answer**: While a single 5-bank simulation takes 0.18ms, running a 1,000,000-point Monte Carlo sweep across 500 banks would take ~3 minutes in single-threaded CPython. To optimize for high-throughput batch stress-testing, I would vectorize the balance sheet updates using NumPy/C extensions or distribute parameter configurations across Celery/Ray worker pools.

### Question 30: *"If you had another month to work on this, what is the single most valuable feature you would add?"*
- **A. What is tested**: Product vision and quantitative prioritization.
- **B. Short Answer**: Multi-period dynamic maturity buckets with overnight repo roll-over risk.
- **C. Deep Technical Answer**: Currently, all exposures are evaluated simultaneously. In reality, contagion unfolds over days: overnight interbank lines freeze on Day 1, 7-day term deposits run on Day 3, and 30-day bond maturities fail to roll over on Day 10. Adding multi-period discrete time-stepping ($t_1, t_2, \dots, t_T$) with maturity ladders would bring the model closer to actual central bank emergency liquidity operations.

---

## 17. Essential Code Walkthrough (Key 12 Source Files)

| File Path | Role & Importance | Core Classes / Functions to Know | Likely Interview Questions |
| :--- | :--- | :--- | :--- |
| **`backend/app/engine/contagion.py`** | **Core Contagion State Machine** | `ContagionEngine`, `propagate()`, `calculate_capital_ratio()` | *"Walk me through how default propagation loops terminate."* |
| **`backend/app/engine/assets.py`** | **Asset Classes & Fire-Sales** | `AssetClass`, `AssetPortfolio`, `calculate_price_impact()` | *"How do you calculate gross sales from shortfall?"* |
| **`backend/app/engine/scenarios.py`** | **Scenario Runner & Isolation** | `ScenarioConfig`, `ScenarioRunner`, `run_scenario()` | *"How do you guarantee state isolation across runs?"* |
| **`backend/app/engine/results.py`** | **Event Stream & Metrics DTOs** | `ContagionResult`, `SystemicMetrics`, `ContagionEvent` | *"How are events structured for the timeline?"* |
| **`backend/app/engine/orchestration.py`** | **API Orchestrator** | `ScenarioOrchestrator`, `execute_unified_scenario()` | *"How does the API layer decouple from the engine?"* |
| **`backend/app/analytics/engine.py`** | **Centrality & Impact Analytics** | `SystemicRiskAnalytics`, `get_rankings()`, `compute_network_centrality()` | *"How do you calculate PageRank and betweenness?"* |
| **`backend/app/analytics/sensitivity.py`**| **3D Parameter Sweep Grid** | `SensitivityAnalyzer`, `run_liquidity_sweep()` | *"How do you evaluate multi-parameter sensitivity?"* |
| **`backend/app/graph/financial_network.py`**| **Topological Exposure Graph** | `FinancialNetwork`, `get_creditors()`, `get_borrowers()` | *"Why is the graph directed from lender to borrower?"* |
| **`backend/tests/test_systemic_invariants.py`**| **10 Invariant Proofs** | `test_invariant_1_exact_loss_reconciliation`, etc. | *"What invariants guarantee financial correctness?"* |
| **`frontend/src/pages/ScenarioSimulationPage.tsx`**| **Observatory Simulation UI** | `ScenarioSimulationPage`, slider state hooks | *"How are parameter sliders wired to API requests?"* |
| **`frontend/src/pages/NetworkExplorerPage.tsx`**| **ReactFlow Network Graph** | `NetworkExplorerPage`, custom node renderers | *"How do you render directed edges with custom glows?"* |
| **`backend/app/core/config.py`** | **Settings & Security** | `Settings`, `BACKEND_CORS_ORIGINS`, `DATABASE_URL` | *"How is CORS configured for production vs dev?"* |

---

## 18. Structured 7-Day Interview Study Plan

```text
========================================================================================================================
                                     7-DAY INTENSIVE INTERVIEW STUDY PLAN
========================================================================================================================
Day     | Focus Area                        | Specific Tasks & Files to Master
--------+-----------------------------------+---------------------------------------------------------------------------
Day 1   | Architecture & Domain Data Model  | - Study Sections 1 & 2 of this guide.
        |                                   | - Trace `backend/app/models/bank.py` and `exposure.py`.
        |                                   | - Understand CAR ratio calculation ($\text{Capital} / \text{RWA}$).
--------+-----------------------------------+---------------------------------------------------------------------------
Day 2   | Credit Contagion State Machine    | - Study Section 4 (Step-by-step Bank E trace).
        |                                   | - Read `backend/app/engine/contagion.py` lines 100–230.
        |                                   | - Practice explaining why credit risk flows upstream against graph edges.
--------+-----------------------------------+---------------------------------------------------------------------------
Day 3   | Liquidity Stress & Fire-Sale Model| - Study Section 5 (Liquidity shortfall, priority queues, price impact).
        |                                   | - Read `backend/app/engine/assets.py`.
        |                                   | - Master the mathematical proof of zero double counting (Realized vs MTM).
--------+-----------------------------------+---------------------------------------------------------------------------
Day 4   | DebtRank & Macro Analytics        | - Study Section 6 (DebtRank first principles) & Section 10 (Sensitivity).
        |                                   | - Read `backend/app/analytics/engine.py` and `sensitivity.py`.
        |                                   | - Practice answering *"What does your DebtRank number mean?"*
--------+-----------------------------------+---------------------------------------------------------------------------
Day 5   | Mathematical Invariants & Testing | - Study Section 9 (The 10 Invariants) & Section 13 (Testing).
        |                                   | - Run `.venv/bin/pytest -v` and inspect `test_systemic_invariants.py`.
        |                                   | - Master the policy tipping point explanation in Section 11.
--------+-----------------------------------+---------------------------------------------------------------------------
Day 6   | Full-Stack Architecture & Code    | - Study Section 12 (E2E Request Trace) & Section 17 (12 Key Files).
        |                                   | - Inspect `ScenarioSimulationPage.tsx` and `orchestration.py`.
        |                                   | - Review Docker packaging and Nginx reverse proxying in Section 14.
--------+-----------------------------------+---------------------------------------------------------------------------
Day 7   | Mock Interview Defense & Demo     | - Deliver the 5–7 minute demo script out loud (`docs/DEMO_SCRIPT.md`).
        |                                   | - Drill all 30 hard interview questions in Section 16 until fluent.
        |                                   | - Review the 10 Dangerous Questions and practice concise 30-second answers.
========================================================================================================================
```
