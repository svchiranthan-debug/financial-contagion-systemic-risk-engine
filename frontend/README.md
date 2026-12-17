# Financial Systemic Risk Observatory (Frontend)

An institutional-grade React + TypeScript + Vite macroprudential analytics dashboard designed for systemic risk monitoring, interbank network visualization, live contagion simulation, and multi-scenario comparative stress testing.

---

## Tech Stack
- **Framework**: React 18 with TypeScript
- **Bundler / Tooling**: Vite 6
- **Styling**: Tailwind CSS with custom terminal/dark palette
- **Network Graph Visualizer**: `@xyflow/react` (React Flow)
- **Financial Visualizations**: `recharts`
- **Iconography**: `lucide-react`
- **HTTP Client**: `axios`

---

## Architectural Layout

```text
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
└── src/
    ├── api/                    # API client modules
    │   ├── client.ts           # Central Axios client
    │   ├── overview.ts         # GET /api/v1/overview
    │   ├── network.ts          # GET /api/v1/analytics/network
    │   ├── banks.ts            # /api/v1/banks, /api/v1/analytics/banks/{id}
    │   ├── scenarios.ts        # /api/v1/scenarios/run, compare, timeline
    │   └── analytics.ts        # /api/v1/analytics/rankings, failure-impact
    ├── types/                  # Strict TypeScript schemas matching FastAPI Pydantic
    ├── utils/                  # Formatters (INR Crores, %), Colors, Graph Layouts
    ├── components/
    │   ├── common/             # MetricCard, StatusBadge, Modal, ErrorAlert
    │   ├── navigation/         # Navbar, Sidebar
    │   ├── charts/             # Recharts (Capital loss, Comparison, Solvency)
    │   ├── network/            # ReactFlow canvas & CustomBankNode
    │   └── timeline/           # Sequenced contagion event scrubber
    └── pages/                  # 7 Macroprudential Views
        ├── OverviewDashboard.tsx      # System health & top risk vectors
        ├── NetworkExplorer.tsx        # Interactive directed graph
        ├── BankDrillDownPage.tsx      # Single-bank balance sheet & centrality
        ├── ScenarioSimulationPage.tsx # Live dual credit + liquidity simulator
        ├── ScenarioComparisonPage.tsx # Multi-scenario stress tester
        ├── SystemicRankingsPage.tsx   # Centrality, Concentration & Impact tables
        └── FailureImpactPage.tsx      # Single-bank default trigger simulator
```

---

## Running the Application

### 1. Start the FastAPI Backend
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### 2. Start the Vite Frontend Dev Server
```bash
cd frontend
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

### 3. Build for Production
```bash
cd frontend
npm run build
```
