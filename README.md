# Financial Contagion & Systemic Risk Engine
### *Macroprudential Systemic Risk Observatory & Quantitative Cascade Simulation Engine*

[![CI Pipeline](https://github.com/svchiranthan-debug/financial-contagion-systemic-risk-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/svchiranthan-debug/financial-contagion-systemic-risk-engine/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?logo=react&logoColor=black)](https://reactjs.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6.svg?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![NetworkX](https://img.shields.io/badge/NetworkX-3.2-blue.svg)](https://networkx.org)
[![Tests](https://img.shields.io/badge/Tests-144%20Passed-brightgreen.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **ACADEMIC & SYNTHETIC DATA DISCLAIMER**  
> This software is a quantitative macroprudential research platform designed to model dual-channel financial contagion dynamics and network fragility. All banking entities, balance sheets, and exposure links are **synthetic demonstration models** calibrated for reproducible mathematical verification. This system is **not** a real-world commercial banking or regulatory capital filing system.

---

## 1. System Architecture & Feedback Loops

The platform couples a **deterministic dual-channel financial contagion engine** with a directed credit network graph and an institutional-grade **Systemic Risk Observatory** dashboard.

```mermaid
flowchart TD
    subgraph Frontend ["Systemic Risk Observatory (React + TypeScript)"]
        UI_OVERVIEW["System Overview Dashboard"]
        UI_NETWORK["Network Explorer (ReactFlow Graph)"]
        UI_DRILLDOWN["Bank Drill-Down Profile"]
        UI_SIM["Scenario Simulator (Dual-Channel)"]
        UI_COMP["Scenario Comparison Matrix"]
        UI_TIME["Forensic Contagion Timeline"]
        UI_RANK["Systemic Importance Rankings"]
    end

    subgraph API ["FastAPI REST Engine (:8000)"]
        API_ROUTER["API Router (/api/v1)"]
        API_ORCH["Scenario Orchestrator"]
        API_ANALYTICS["Systemic Risk Analytics"]
    end

    subgraph CoreEngine ["Financial Contagion Engine Core"]
        ENG_CONTAGION["ContagionEngine (Deterministic State)"]
        ENG_CREDIT["Channel 1: Bilateral Credit Write-Downs"]
        ENG_LIQUIDITY["Channel 2: Liquidity Outflow & Fire-Sales"]
        ENG_MTM["Linear Price Impact & MTM Revaluation"]
        ENG_DEBTRANK["DebtRank & Insolvency Evaluation"]
    end

    subgraph NetworkGraph ["Topological Exposure Graph"]
        GRAPH_NX["NetworkX Multi-DiGraph (Lender -> Borrower)"]
    end

    subgraph Persistence ["Persistence Layer"]
        DB_MODELS["SQLAlchemy Models (Bank, Exposure)"]
        DB_STORE[("PostgreSQL / SQLite Storage")]
    end

    UI_OVERVIEW & UI_NETWORK & UI_SIM & UI_COMP & UI_TIME -->|JSON REST| API_ROUTER
    API_ROUTER --> API_ORCH & API_ANALYTICS
    API_ORCH & API_ANALYTICS --> ENG_CONTAGION
    ENG_CONTAGION <--> GRAPH_NX
    ENG_CONTAGION --> ENG_CREDIT & ENG_LIQUIDITY
    ENG_LIQUIDITY --> ENG_MTM
    ENG_CREDIT & ENG_MTM --> ENG_DEBTRANK
    GRAPH_NX <--> DB_MODELS
    DB_MODELS <--> DB_STORE
```

### Contagion Feedback Mechanics:
```text
  [Initial Trigger Default]
             │
             ▼
  ┌───────────────────────┐
  │ Channel 1: Credit     │ ──▶ Write-Down on Creditors: ΔC = E_ij * (1 - R_ij)
  └───────────────────────┘          │
             │                       ▼
             │              [Capital Ratio Check: CAR < 8.00%]
             │                       │
             ▼                       ▼
  ┌───────────────────────┐   [Secondary Cascade Default] ──┐
  │ Channel 2: Liquidity  │                                 │
  └───────────────────────┘                                 │
             │                                              │
             ▼                                              │
  [Deposit Outflows: λ * L]                                 │
             │                                              │
             ▼                                              │
  [Cash Exhaustion & Shortfall]                             │
             │                                              │
             ▼                                              │
  [Priority Asset Fire-Sales (Govt -> Corp -> Equity)]      │
             │                                              │
             ▼                                              │
  [Market Price Impact: ΔP/P = μ * α * Volume]              │
             │                                              │
             ▼                                              │
  [System-Wide Mark-to-Market (MTM) Revaluation Loss] ──────┘
```

---

## 2. Core Mathematical Formulation

### A. Balance Sheet & Asset Portfolio
Each institution $i$ maintains capital $C_i$, assets $A_i = L_i + C_i$, cash reserves $\text{Cash}_i$, and risk-weighted assets $\text{RWA}_i$. Illiquid assets are allocated across three classes:
$$A_{i, \text{gov}} = 0.50 \times (A_i - \text{Cash}_i), \quad A_{i, \text{corp}} = 0.35 \times (A_i - \text{Cash}_i), \quad A_{i, \text{eq}} = 0.15 \times (A_i - \text{Cash}_i)$$

### B. Credit Write-Downs
Upon borrower $j$ default, creditor $i$ suffers an immediate write-down:
$$\Delta C_{i, \text{credit}} = \sum_{j \in \text{Defaulted}} E_{ij} \times \left(1 - R_{ij}\right)$$

### C. Forced Asset Sales & Realized Haircuts
To meet deposit run shortfall $\Omega_i = \max(0, \lambda L_i - \text{Cash}_i)$, assets are sold in priority sequence:
$$\text{Gross Sold}_{i, k} = \min\left(A_{i, k}, \frac{\Omega_{i, \text{rem}}}{P_k \times (1 - h_k)}\right)$$
$$\Delta C_{i, \text{realized}} = \sum_k \text{Gross Sold}_{i, k} \times P_k \times h_k \quad (h_{\text{gov}}=2\%, h_{\text{corp}}=10\%, h_{\text{eq}}=25\%)$$

### D. Asset Price Impact & MTM Revaluation
$$\frac{\Delta P_k}{P_k} = \min\left(0.70, \mu \times \alpha_k \times \sum_i \text{Gross Sold}_{i, k}\right)$$
$$\Delta C_{i, \text{MTM}} = \sum_k A_{i, k, \text{remaining}} \times \left(P_{k, \text{before}} - P_{k, \text{after}}\right)$$

### E. Exact Loss Reconciliation
$$\Delta C_{\text{sys, total}} = \sum_i \left(\Delta C_{i, \text{credit}} + \Delta C_{i, \text{realized}} + \Delta C_{i, \text{MTM}}\right)$$
$$\text{DebtRank} = \frac{\Delta C_{\text{sys, total}}}{\sum_{i=1}^N C_i^{(0)}} \in [0, 1]$$

---

## 3. Canonical Regression Benchmarks

Benchmarked against the canonical 5-bank deterministic network with Bank E ($C_E = \text{₹800 Cr}$) as initial trigger:

| Metric | 0% Liquidity Shock | 20% Liquidity Shock | 40% Liquidity Shock |
| :--- | :---: | :---: | :---: |
| **Defaulted Institutions** | 3 (Bank E, Bank B, Bank A) | 5 (All 5 Default) | 5 (All 5 Default) |
| **Distressed Institutions** | 2 (Bank C, Bank D) | 0 | 0 |
| **Propagation Rounds** | 4 Rounds | 2 Rounds | 2 Rounds |
| **Counterparty Credit Loss** | ₹990.0000 Cr | ₹990.0000 Cr | ₹990.0000 Cr |
| **Total Liquidity Shortfall** | ₹0.0000 Cr | ₹1,540.0000 Cr | ₹7,480.0000 Cr |
| **Gross Forced Asset Sales** | ₹0.0000 Cr | ₹1,591.2968 Cr | ₹8,136.6471 Cr |
| **Realized Liquidation Haircut** | ₹0.0000 Cr | ₹31.4286 Cr | ₹152.6531 Cr |
| **Mark-to-Market Loss** | ₹0.0000 Cr | ₹419.0412 Cr | ₹1,413.1437 Cr |
| **Total Systemic Capital Loss** | **₹990.0000 Cr** | **₹1,440.4697 Cr** | **₹2,555.7968 Cr** |
| **Systemic DebtRank Score** | **0.3000 (30.00%)** | **0.4365 (43.65%)** | **0.7745 (77.45%)** |
| **Reconciliation Accuracy** | **100.0000% Exact** | **100.0000% Exact** | **100.0000% Exact** |

*See [docs/CANONICAL_BENCHMARKS.md](./docs/CANONICAL_BENCHMARKS.md) and [docs/MODEL.md](./docs/MODEL.md) for full proofs.*

---

## 4. Policy Intervention Findings

Under Bank E trigger default + 20% systemic liquidity shock:
- **Capital Buffers (+20%)**: Generates a **$-68.31\%$ non-linear tipping point** (loss drops from ₹1,440.47 Cr to ₹456.54 Cr) by preventing intermediary Bank B from breaching CAR threshold $\tau = 8.00\%$.
- **Liquidity Buffers (+30% Cash)**: Dampens fire-sale losses by $-23.73\%$, but does not absorb direct counterparty credit defaults.
- **Large Exposure Limits (-30% Claims)**: Linearly reduces direct credit losses by $-20.62\%$.

*See [docs/POLICY_INTERVENTION_ANALYSIS.md](./docs/POLICY_INTERVENTION_ANALYSIS.md) and [docs/NETWORK_SYSTEMICITY_ANALYSIS.md](./docs/NETWORK_SYSTEMICITY_ANALYSIS.md).*

---

## 5. Technology Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, NetworkX, Matplotlib, NumPy.
- **Frontend**: React 18, TypeScript 5.7, Vite 6, Tailwind CSS, Recharts, @xyflow/react, Lucide Icons.
- **Testing**: Pytest 8 (124 tests), Vitest + React Testing Library + jsdom (20 tests).
- **Deployment**: Multi-stage Docker, Nginx, Docker Compose, GitHub Actions CI.

---

## 6. Quickstart & Installation

### A. Docker Compose (Recommended)
```bash
# Clone repository
git clone https://github.com/svchiranthan-debug/financial-contagion-systemic-risk-engine.git
cd financial-contagion-engine

# Build and start services
docker-compose up --build
```
- Frontend Observatory: `http://localhost:80`
- FastAPI OpenAPI Docs: `http://localhost:8000/docs`

---

### B. Local Development Setup

#### 1. Backend Setup
```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI backend
PYTHONPATH=backend uvicorn app.main:app --reload --port 8000 --host 127.0.0.1
```

#### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 7. Running Tests & Reproducing Experiments

```bash
# 1. Run complete backend test suite (124 tests)
.venv/bin/pytest -v

# 2. Run model invariant tests
.venv/bin/pytest backend/tests/test_systemic_invariants.py -v

# 3. Run frontend unit tests and E2E user journeys (20 tests)
cd frontend && npm test -- --run

# 4. Build production frontend bundle
cd frontend && npm run build

# 5. Reproduce Phase 10 quantitative experiments and generate figures
.venv/bin/python3 analysis/run_experiments.py
```

Generated research figures will be saved directly into `docs/figures/`:
- `fig1_liquidity_vs_systemic_loss.png`
- `fig2_recovery_vs_systemic_loss.png`
- `fig3_liquidity_vs_defaults.png`
- `fig4_centrality_vs_failure_impact.png`
- `fig5_policy_interventions_comparison.png`
- `fig6_contagion_waterfall_bank_e.png`

---

## 8. Documentation Index

- [docs/CANONICAL_BENCHMARKS.md](./docs/CANONICAL_BENCHMARKS.md): Official baseline benchmarks.
- [docs/MODEL.md](./docs/MODEL.md): Complete mathematical specification and equations.
- [docs/LIMITATIONS.md](./docs/LIMITATIONS.md): Transparent disclosure of model boundaries.
- [docs/NETWORK_SYSTEMICITY_ANALYSIS.md](./docs/NETWORK_SYSTEMICITY_ANALYSIS.md): Centrality vs failure impact correlation analysis.
- [docs/POLICY_INTERVENTION_ANALYSIS.md](./docs/POLICY_INTERVENTION_ANALYSIS.md): Macroprudential policy experiments.
- [docs/PHASE_10_VALIDATION.md](./docs/PHASE_10_VALIDATION.md): Formal mathematical validation report.
- [docs/FINAL_RELEASE_AUDIT.md](./docs/FINAL_RELEASE_AUDIT.md): Production release gate audit.

---

## 9. License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
