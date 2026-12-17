# GitHub Presentation Guide & Repository Metadata

---

## 1. GitHub Repository Short Description (< 160 Characters)

```text
Deterministic financial contagion & systemic risk engine modeling credit default cascades, liquidity fire-sales, and DebtRank with a React risk observatory.
```
*(157 characters)*

---

## 2. GitHub Topics / Tags
`systemic-risk` `financial-contagion` `debtrank` `macroprudential` `fastapi` `react` `typescript` `networkx` `recharts` `reactflow` `python` `docker`

---

## 3. Short Project Overview
The **Financial Contagion & Systemic Risk Engine** is a quantitative macroprudential simulation platform and interactive risk observatory. It models how a single bank default propagates through bilateral credit claims and forced asset liquidations to trigger systemic financial instability.

---

## 4. Key Platform Features

- **Dual-Channel Contagion Mechanics**:
  - *Channel 1 (Credit)*: Round-based bilateral default write-downs with customizable recovery rates ($R_i$).
  - *Channel 2 (Liquidity)*: Priority asset fire-sales (`Govt` $\to$ `Corp` $\to$ `Equity`) with linear market price depression and system-wide mark-to-market losses.
- **Quantitative Macroprudential Analytics**:
  - Institutional systemic importance rankings across PageRank, Betweenness Centrality, Exposure Leverage, and DebtRank.
  - 3D sensitivity sweeps across liquidity shocks, recovery rates, and price impact elasticity.
  - Policy intervention testing (proving $-68.3\%$ loss reduction under +20% capital buffers).
- **Systemic Risk Observatory UI**:
  - Directed interbank credit network graph with dynamic edge weighting (@xyflow/react).
  - Multi-scenario comparative charts and side-by-side impact matrices (Recharts).
  - Step-by-step forensic contagion event timeline.
- **Rigorous Invariant Verification**:
  - 10 structural mathematical invariants guaranteeing loss conservation, channel mutual exclusivity, state isolation, and zero database mutation.
- **Production Packaging & CI/CD**:
  - Multi-stage Docker deployment, Nginx reverse proxy, Docker Compose, and automated GitHub Actions CI.

---

## 5. Architecture Summary
```text
React 18 / TypeScript Observatory  ──[REST / JSON]──▶  FastAPI Gateway (:8000)
                                                               │
┌──────────────────────────────────────────────────────────────▼────────────────────────────────┐
│ Scenario Orchestrator & Analytics Layer (In-Memory Isolation)                                 │
├───────────────────────────────────────────────────────────────────────────────────────────────┤
│ Contagion Engine Core (Credit Write-Downs, Liquidity Run, Fire-Sales, Price Impact, MTM Loss)  │
├───────────────────────────────────────────────────────────────────────────────────────────────┤
│ Topological Graph (NetworkX Multi-DiGraph) & Persistence (SQLAlchemy 2.0 / SQLite / Postgres) │
└───────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Canonical Benchmarks (Bank E Trigger Default)

| Benchmark Scenario | Defaults / Distressed | Total Systemic Loss | DebtRank | Execution Latency |
| :--- | :---: | :---: | :---: | :---: |
| **0% Liquidity Shock** | 3 Defaults / 2 Distressed | **₹990.0000 Cr** | **0.3000 (30.0%)** | **0.144 ms** |
| **20% Liquidity Shock** | 5 Defaults / 0 Distressed | **₹1,440.4697 Cr** | **0.4365 (43.7%)** | **0.225 ms** |
| **40% Liquidity Shock** | 5 Defaults / 0 Distressed | **₹2,555.7968 Cr** | **0.7745 (77.5%)** | **0.191 ms** |

---

## 7. Technology Stack & Verification
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, NetworkX 3.2, Matplotlib, NumPy, Pytest.
- **Frontend**: React 18, TypeScript 5.7, Vite 6, Tailwind CSS, Recharts, @xyflow/react, Vitest.
- **Testing**: **144 / 144 automated tests passing** (124 Pytest + 20 Vitest).
- **Deployment**: Docker, Docker Compose, Nginx, GitHub Actions CI.
