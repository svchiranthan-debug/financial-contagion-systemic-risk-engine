# Systemic Risk Observatory — 5 to 7 Minute Interview Demo Script

**Role**: Quantitative Software Engineer / Financial Risk Systems Engineer  
**Project**: Financial Contagion & Systemic Risk Engine  
**Observatory URL**: `http://localhost:5173` (or `http://localhost:80`)  
**Target Duration**: 5–7 Minutes  

---

## Pitch Hook (Opening 30 Seconds)

> *"In 2008 and 2023, we saw that financial crises don't happen because all banks fail simultaneously. They happen because one institution defaults, triggering a chain reaction of counterparty write-downs and panic asset liquidations that mark down balance sheets across the entire market.*
> 
> *I built the **Financial Contagion & Systemic Risk Engine** — a deterministic quantitative platform that models both credit contagion and liquidity fire-sale feedback loops across directed interbank networks, complete with real-time macroprudential analytics and an interactive risk observatory."*

---

## Step-by-Step Demonstration Walkthrough

### Step 1: System Overview Dashboard (0:30 – 1:00)
- **What I Click**: Open the application at the root route (`Overview`).
- **What Result Appears**: 
  - Summary metric cards displaying **5 Banks**, **₹31,000 Cr Assets**, **₹3,300 Cr Total Capital**, **₹1,150 Cr Interbank Claims**, and **12.73% Average CAR**.
  - Systemic risk dimension summary highlighting Tier 1 critical institutions.
- **What I Explain**: 
  - *"Here we see our aggregate financial network balance sheet. All data is structured with exact Decimal arithmetic to ensure mathematical conservation."*
- **Technical Concept Demonstrated**: Domain entity aggregation, high-performance API serialization.

---

### Step 2: Interactive Directed Network Explorer (1:00 – 1:45)
- **What I Click**: Click **Network Explorer** in the sidebar.
- **What Result Appears**:
  - ReactFlow directed graph rendering 5 banks ($A, B, C, D, E$) with directed edge arrows ($Lender \to Borrower$) weighted by exposure amount.
- **What I Explain**:
  - *"In this graph, arrows point in the direction of lending: $Lender \to Borrower$. For example, Bank A has lent ₹500 Cr to Bank B, and Bank B has lent ₹300 Cr to Bank E."*
  - *"Notice the crucial directional insight: credit risk flows **upstream** from debtor to creditor when a debtor defaults."*
- **Technical Concept Demonstrated**: Directed topological graph modeling, custom node status indicators, ReactFlow dynamic layout.

---

### Step 3: Bank E Drill-Down (1:45 – 2:15)
- **What I Click**: Click on **Bank E** node in the graph (or navigate to `Bank Drill-Down`).
- **What Result Appears**:
  - Institutional balance sheet modal opens: Capital: **₹800 Cr**, Total Liabilities: **₹5,800 Cr**, Cash: **₹600 Cr**, RWA: **₹6,000 Cr**.
  - In-degree: 1 (Borrowing ₹300 Cr from Bank B), Out-degree: 0 (No outgoing interbank lending).
- **What I Explain**:
  - *"Bank E has zero outgoing interbank claims. A naive centrality metric like PageRank would classify it as peripheral. But let's see what happens when Bank E defaults."*
- **Technical Concept Demonstrated**: Deep institutional profile inspection, balance sheet decomposition.

---

### Step 4: Scenario Simulator — 0% Liquidity Shock (Pure Credit Contagion) (2:15 – 3:00)
- **What I Click**: Navigate to `Scenario Simulator`. Select **Bank E** as initial default. Set **Liquidity Shock = 0%**. Click **Run Stress Simulation**.
- **What Result Appears**:
  - Results appear in **< 1ms**: **3 Defaults** (E, B, A), **2 Distressed** (C, D), Total Capital Loss: **₹990.00 Cr**, Systemic DebtRank: **30.00%**.
  - Forensic Timeline shows step-by-step rounds:
    - **Round 0**: Bank E defaults exogenously.
    - **Round 1**: Bank B loses ₹240 Cr (₹300 Cr claim $\times 80\%$ LGD), breaching CAR ($4.50\% < 8.00\%$) $\to$ Bank B defaults.
    - **Round 2**: Bank A loses ₹400 Cr (₹500 Cr claim on B $\times 80\%$ LGD), breaching CAR ($7.50\% < 8.00\%$) $\to$ Bank A defaults.
    - **Round 3**: Banks C and D suffer write-downs from Bank A, becoming distressed.
- **What I Explain**:
  - *"Even with zero market illiquidity, a single failure at Bank E cascades through the intermediation chain to wipe out 30% of total system capital across 4 rounds."*
- **Technical Concept Demonstrated**: Round-based deterministic state machine, regulatory CAR threshold evaluation, event stream logging.

---

### Step 5: Scenario Simulator — 20% Liquidity Shock (Fire-Sale Amplification) (3:00 – 3:45)
- **What I Click**: Adjust the **Liquidity Outflow Shock slider to 20%**. Click **Run Stress Simulation**.
- **What Result Appears**:
  - Results update instantly: **5 Defaults (100% System Failure)**.
  - Shortfall: **₹1,540.00 Cr**, Gross Asset Sales: **₹1,591.30 Cr**, Realized Haircut: **₹31.43 Cr**, Mark-to-Market Loss: **₹419.04 Cr**, Total Loss: **₹1,440.47 Cr**, DebtRank: **43.65%**.
- **What I Explain**:
  - *"Now observe what happens when we introduce a 20% deposit run. Banks exhaust their cash and are forced into fire-sales in priority order: Government Bonds (2% haircut), Corporate Bonds (10%), and Equities (25%)."*
  - *"These sales depress market prices, inflicting ₹419.04 Cr of mark-to-market losses on all asset holders. This pushes the surviving banks C and D over the edge into insolvency."*
- **Technical Concept Demonstrated**: Priority liquidation queue, linear market impact elasticity, mutual exclusivity between realized haircuts and MTM losses.

---

### Step 6: Multi-Scenario Comparison Matrix (3:45 – 4:30)
- **What I Click**: Navigate to `Scenario Comparison`.
- **What Result Appears**:
  - Comparative delta chart showing 0% vs 20% vs 40% liquidity shocks side by side.
  - Systemic loss jumps from **₹990 Cr** $\to$ **₹1,440.47 Cr** $\to$ **₹2,555.80 Cr** (DebtRank: **77.45%**).
- **What I Explain**:
  - *"Our comparison engine isolates simulation state in memory, leaving the database completely unmutated. This guarantees zero state leakage across comparative runs."*
- **Technical Concept Demonstrated**: Multi-scenario in-memory isolation, non-destructive simulation execution.

---

### Step 7: Systemic Importance Leaderboard (4:30 – 5:15)
- **What I Click**: Navigate to `Systemic Rankings`.
- **What Result Appears**:
  - Rankings table displaying Bank E as **#1 in Failure Impact (30.0% DebtRank)**, Bank B as **#1 in Betweenness Centrality (0.2500)**, and Bank B as **#1 in Concentration Leverage**.
- **What I Explain**:
  - *"The observatory ranks banks along three independent vectors: Topological Centrality, Concentration Leverage, and Actual Simulated Failure Impact. We proved statistically that debt liabilities have a +0.68 correlation with systemic fallout."*
- **Technical Concept Demonstrated**: Multi-dimensional macroprudential scoring, graph centrality algorithms.

---

### Step 8: Macroprudential Policy Interventions (5:15 – 6:00)
- **What I Click**: Refer to Policy Intervention Analysis in documentation or chart visualizer.
- **What Result Appears**:
  - Demonstration that a **+20% Capital Buffer** halts the Bank E cascade at Round 1, dropping total systemic loss by **$-68.31\%$** (from ₹1,440.47 Cr to ₹456.54 Cr).
- **What I Explain**:
  - *"We ran controlled policy experiments. A +20% capital buffer creates a dramatic non-linear tipping point by protecting Bank B from breaching the regulatory minimum, preventing the second-round contagion entirely."*
- **Technical Concept Demonstrated**: Non-linear systemic tipping points, policy stress-testing.

---

## Closing Summary (6:00 – 6:30)

> *"To ensure academic and financial rigor, the entire system is verified against 10 formal mathematical invariants, 144 automated tests with 100% pass rate, sub-millisecond execution latency, and clean multi-stage Docker packaging."*
