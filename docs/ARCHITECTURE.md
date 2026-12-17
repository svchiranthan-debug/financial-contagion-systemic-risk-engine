# System Architecture & Technical Specification

**Project**: Financial Contagion & Systemic Risk Engine  
**Observatory Frontend**: Financial Systemic Risk Observatory  
**Version**: 1.0.0 (Production / Release Candidate)  

---

## 1. High-Level System Architecture

The platform is designed with a **unidirectional dependency pipeline** that cleanly decouples UI visualization, scenario orchestration, mathematical simulation, graph topology, and persistence.

```mermaid
flowchart TD
    subgraph UI ["Observatory Frontend (React 18 + Vite + TypeScript)"]
        SPA["Single Page Application (React Router / Tabs)"]
        STORE["Local State & React Hooks"]
        RF["Network Topology Explorer (@xyflow/react)"]
        CHARTS["Macro Analytics & Loss Visualizers (Recharts)"]
    end

    subgraph API_GW ["FastAPI Gateway (:8000)"]
        ROUTERS["API Routers (/api/v1)"]
        CORS["Configurable CORS Middleware"]
        PYDANTIC["Pydantic v2 Request/Response Validation"]
    end

    subgraph ORCHESTRATION ["Analytics & Orchestration Layer"]
        ORCH["ScenarioOrchestrator (In-Memory Isolation)"]
        ANALYTICS["SystemicRiskAnalytics (Centrality, Rankings)"]
        SENSITIVITY["SensitivityAnalyzer (Grid Sweeps)"]
    end

    subgraph ENGINE ["Financial Contagion Engine Core"]
        ENGINE_CORE["ContagionEngine (State Machine)"]
        CREDIT_CH["Channel 1: Bilateral Default Propagation"]
        LIQ_CH["Channel 2: Liquidity Outflow & Shortfall"]
        FIRESALE["Priority Asset Liquidation Queue"]
        PRICE_IMPACT["Linear Price Depression Model"]
        MTM_REVAL["System-Wide Mark-to-Market Loss"]
    end

    subgraph GRAPH ["Topological Domain Layer"]
        NX_GRAPH["FinancialNetwork (NetworkX Multi-DiGraph)"]
    end

    subgraph PERSISTENCE ["Persistence & Models Layer"]
        MODELS["SQLAlchemy Declarative Models (Bank, Exposure)"]
        DB[("PostgreSQL / SQLite Database")]
    end

    SPA --> STORE
    STORE --> RF & CHARTS
    STORE -->|HTTP / JSON REST| API_GW
    API_GW --> ROUTERS
    ROUTERS --> CORS --> PYDANTIC
    PYDANTIC --> ORCHESTRATION
    ORCHESTRATION --> ENGINE
    ENGINE --> GRAPH
    GRAPH --> PERSISTENCE
    PERSISTENCE --> DB
```

---

## 2. Backend Architecture

The backend is built with **FastAPI** on **Python 3.12**, organized into modular, strictly isolated domain boundaries:

```text
backend/app/
├── api/
│   └── routes/
│       ├── health.py             # Liveness and readiness probes
│       ├── banks.py              # Bank entities and balance sheet inspection
│       ├── exposures.py          # Bilateral credit claims and counterparty limits
│       ├── scenarios.py          # Unified scenario execution and multi-scenario comparison
│       └── analytics.py          # Centrality metrics, network graph topology, systemic rankings
├── analytics/
│   ├── engine.py                 # Network centrality, concentration leverage, failure impact
│   ├── metrics.py                # Strongly typed analytics data models
│   └── sensitivity.py            # 3D parameter sweep engine (Liquidity, Recovery, Market Depth)
├── core/
│   └── config.py                 # Pydantic BaseSettings, CORS parsing, environment injection
├── database/
│   ├── session.py                # Thread-local SQLAlchemy session factory & get_db dependency
│   └── seed.py                   # Deterministic synthetic banking networks
├── engine/
│   ├── assets.py                 # Asset classes, haircut rates, linear price impact functions
│   ├── contagion.py              # Core ContagionEngine (credit write-downs, CAR thresholds)
│   ├── scenarios.py              # ScenarioConfig, ScenarioRunner, stress matrix sweeps
│   ├── orchestration.py          # ScenarioOrchestrator (timeline serialization, multi-comparison)
│   └── results.py                # ContagionResult, SystemicMetrics, ContagionEvent streams
├── graph/
│   └── financial_network.py      # NetworkX MultiDiGraph wrapper (lender -> borrower directional edges)
└── models/
    ├── bank.py                   # Bank SQLAlchemy model (capital, assets, cash, status)
    └── exposure.py               # Exposure SQLAlchemy model (lender_id, borrower_id, amount, recovery)
```

---

## 3. Frontend Architecture

The frontend is a specialized single-page risk observatory built with **React 18**, **TypeScript 5.7**, and **Tailwind CSS**:

```text
frontend/src/
├── api/
│   ├── client.ts                 # Axios instance with configurable VITE_API_BASE_URL & interceptors
│   └── types.ts                  # TypeScript mirror of backend Pydantic API response schemas
├── components/
│   ├── common/                   # Reusable UI primitives (StatusBadge, MetricCard, ErrorBoundary)
│   ├── layout/                   # Header, Navbar, PageContainer
│   ├── navigation/               # Desktop Sidebar, Mobile Slide-Over Drawer
│   ├── network/                  # Custom ReactFlow nodes (glow indicators, dynamic edge strokes)
│   ├── scenario/                 # Parameter sliders, dual-channel controls, timeline filter
│   └── comparison/               # Multi-scenario delta tables and comparison radar/bar charts
├── pages/
│   ├── OverviewDashboard.tsx     # Aggregate balance sheet metrics & top systemic vectors
│   ├── NetworkExplorerPage.tsx   # Interactive directed graph with node drill-down modal
│   ├── BankDrilldownPage.tsx     # Institutional solvency, exposure leverage, and failure fallout
│   ├── ScenarioSimulationPage.tsx# Live dual-channel stress simulation and event stream
│   ├── ScenarioComparisonPage.tsx# Multi-scenario comparative impact tables
│   ├── ContagionTimelinePage.tsx # Sequenced chronological forensic event stream
│   └── SystemicRankingsPage.tsx  # Multi-vector institutional importance leaderboard
└── test/
    ├── setup.ts                  # jsdom environment setup & ResizeObserver mock
    ├── formatters.test.ts        # Currency and percentage formatting unit tests
    ├── apiClient.test.ts         # Axios mock interceptor tests
    └── e2eJourneys.test.tsx      # Complete user journey integration tests
```

---

## 4. Scenario Execution & Simulation Flow

When an analyst triggers a scenario via the UI or API, the following deterministic execution pipeline runs:

```mermaid
sequenceDiagram
    autonumber
    actor Analyst as Analyst / UI
    participant API as FastAPI Router
    participant Orchestrator as ScenarioOrchestrator
    participant Engine as ContagionEngine
    participant Network as FinancialNetwork
    participant DB as SQLite / Postgres

    Analyst->>API: POST /api/v1/scenarios/run (Trigger IDs, Liquidity Shock, Recovery Override)
    API->>Orchestrator: execute_unified_scenario(request)
    Orchestrator->>DB: Query current Banks & Exposures
    DB-->>Orchestrator: Return institutional balance sheets & claims
    Orchestrator->>Engine: ContagionEngine(banks, exposures) [In-Memory State]
    
    rect rgb(240, 245, 255)
        Note over Engine: Phase 1: Pure Credit Contagion Loop
        Engine->>Engine: Set initial trigger banks to DEFAULTED
        loop While new defaults occur
            Engine->>Network: Identify upstream creditors of defaulted banks
            Engine->>Engine: Write down capital: ΔC = Exposure * (1 - Recovery)
            Engine->>Engine: Evaluate CAR = Capital / RWA
            alt CAR < 8.00%
                Engine->>Engine: Transition Bank to DEFAULTED (Round r)
            else CAR < Initial CAR
                Engine->>Engine: Transition Bank to DISTRESSED
            end
        end
    end

    rect rgb(255, 245, 240)
        Note over Engine: Phase 2: Liquidity Outflow & Fire-Sale Contagion
        Engine->>Engine: Compute deposit run: Outflow = λ * Liabilities
        Engine->>Engine: Absorb with cash; compute Shortfall = Outflow - Cash
        loop Priority Queue: Govt Bonds -> Corp Bonds -> Equities
            Engine->>Engine: Gross Sold = min(Holdings, Shortfall / (P * (1 - Haircut)))
            Engine->>Engine: Realized Haircut Loss = Gross Sold * P * Haircut
        end
        Engine->>Engine: Depreciate market price: ΔP/P = μ * α * Volume
        Engine->>Engine: Revalue remaining portfolios (Mark-to-Market Loss)
    end

    Engine-->>Orchestrator: Return ContagionResult (Summaries, Events, SystemicMetrics)
    Orchestrator->>Orchestrator: Compute Systemic DebtRank = Loss / Total Capital
    Orchestrator-->>API: Return UnifiedScenarioResult JSON
    API-->>Analyst: Render Timeline, Network Status, & Impact Charts
    Note over DB: Database entities remain 100% UNMUTATED
```

---

## 5. Mathematical Loss Accounting Reconciliation

The engine enforces an exact, non-overlapping loss decomposition identity verified across all test runs:

$$\Delta C_{\text{sys, total}} = \sum_{i=1}^N \left(\Delta C_{i, \text{credit}} + \Delta C_{i, \text{realized}} + \Delta C_{i, \text{MTM}}\right)$$

```text
+--------------------------------------------------------------------------------------------------+
|                                    TOTAL SYSTEMIC CAPITAL LOSS                                    |
+------------------------------------+------------------------------------+------------------------+
| 1. Counterparty Credit Losses      | 2. Realized Liquidation Losses     | 3. Mark-to-Market      |
|    - Direct bilateral write-downs  |    - Execution haircut discount    |    - Secondary asset   |
|    - Occurs on defaulted debtor    |    - Incurred by liquidating banks |      price depression  |
|    - Capped at exposure amount     |    - Priority asset sales queue    |    - Sunk on holdings  |
+------------------------------------+------------------------------------+------------------------+
```

---

## 6. Testing & Quality Architecture

```text
Testing Layer               | Framework         | Scope & Verification Focus
----------------------------+-------------------+----------------------------------------------------
Structural Invariants (10)  | Pytest            | Loss conservation, monotonicity, state isolation
Sensitivity Sweeps (3D)     | Pytest            | Multi-parameter grid evaluations (0%-50% shocks)
E2E API Contract Tests      | Pytest + HTTPX    | 1:1 Schema parity, error handling, status codes
Financial Contagion Unit    | Pytest            | Priority queues, price elasticity, cyclic graphs
Frontend Component Tests    | Vitest + RTL      | Formatters, badges, metric cards, theme colors
Frontend User Journeys      | Vitest + jsdom    | Full multi-tab user navigation and state simulation
Production Asset Build      | Vite + TypeScript | Type safety, chunk splitting, tree shaking
```
