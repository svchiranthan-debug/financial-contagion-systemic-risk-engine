# Technical Code Defense: End-to-End Scenario Execution Path

**Project**: Financial Contagion & Systemic Risk Engine  
**Purpose**: Code-level line-by-line defense of how a simulation request is received, validated, orchestrated, executed, reconciled, serialized, and rendered in the UI.

---

## 1. Request Lifecycle & Architecture Trace

```text
[React UI: ScenarioSimulationPage.tsx]
      │
      ▼  (HTTP POST JSON via Axios)
[API Client: frontend/src/api/client.ts]
      │
      ▼  (REST Request)
[FastAPI Router: backend/app/api/routes/scenarios.py]
      │
      ▼  (Pydantic v2 Validation: ScenarioExecutionRequest)
[Orchestrator: backend/app/engine/orchestration.py]
      │
      ▼  (Read-Only Database Query: Bank & Exposure Models)
[ScenarioRunner: backend/app/engine/scenarios.py]
      │
      ▼  (In-Memory State Construction)
[ContagionEngine: backend/app/engine/contagion.py]
      │
      ├─▶ Channel 1: Bilateral Default Loop (Round-Based Credit Write-Downs)
      │
      └─▶ Channel 2: Liquidity Outflow & Priority Fire-Sales (backend/app/engine/assets.py)
      │
      ▼  (SystemicMetrics & Forensic Event Stream)
[ContagionResult: backend/app/engine/results.py]
      │
      ▼  (DebtRank Calculation: Total Loss / Total Capital)
[Pydantic Response: UnifiedScenarioResult]
      │
      ▼  (HTTP 200 OK JSON)
[React State Update & Recharts / ReactFlow Visualization]
```

---

## 2. Detailed Code Path Breakdown

### Step 1: Frontend User Interaction
- **File**: `frontend/src/pages/ScenarioSimulationPage.tsx`
- **Component Logic**: Analyst adjusts slider `liquidityShock` (e.g. `0.20`), checks `Bank E (ID: 5)` in the initial defaults checkbox list, and clicks **"Run Stress Simulation"**.
- **Handler**: `handleRunScenario()` formats request parameters and invokes `apiClient.post('/scenarios/run', payload)`.

---

### Step 2: Axios HTTP Client & Interceptors
- **File**: `frontend/src/api/client.ts`
- **Logic**: Resolves `baseURL` via `import.meta.env.VITE_API_BASE_URL || '/api/v1'`. Sends `POST` request with `Content-Type: application/json`. Error interceptor catches non-2xx responses and surfaces structured user alerts.

---

### Step 3: FastAPI Route & Pydantic Validation
- **File**: `backend/app/api/routes/scenarios.py`
- **Function**: `run_scenario_endpoint(request: ScenarioExecutionRequest, db: Session = Depends(get_db))`
- **Validation**: Pydantic validates:
  - `initial_default_bank_ids: List[int]` (non-empty list of valid integer IDs).
  - `liquidity_shock_ratio: Decimal` (bounded in `[0.0, 1.0]`).
  - `recovery_rate_override: Optional[Decimal]` (bounded in `[0.0, 1.0]` if provided).
  - `capital_ratio_threshold: Decimal` (defaults to `0.0800`).

---

### Step 4: Scenario Orchestration Layer
- **File**: `backend/app/engine/orchestration.py`
- **Class**: `ScenarioOrchestrator`
- **Method**: `execute_unified_scenario(request: ScenarioExecutionRequest)`
- **Logic**:
  1. Queries active database session for all banks and exposures: `db.query(Bank).all()`, `db.query(Exposure).all()`.
  2. Instantiates an isolated `ContagionEngine(banks=banks, exposures=exposures)`.
  3. Maps API parameters to an internal `ScenarioConfig`.
  4. Delegates execution to `ScenarioRunner(engine=engine).run_scenario(config)`.

---

### Step 5: In-Memory ScenarioRunner Isolation
- **File**: `backend/app/engine/scenarios.py`
- **Class**: `ScenarioRunner`
- **Method**: `run_scenario(config: ScenarioConfig) -> ScenarioResult`
- **Logic**:
  - Clones bank attributes into ephemeral dictionaries (`capital`, `status`, `cash`, `holdings`).
  - Sets up scenario parameter overrides (e.g. `recovery_rate_override`, `market_impact_multiplier`).
  - Ensures underlying database models are **never mutated**.

---

### Step 6: ContagionEngine Core Simulation
- **File**: `backend/app/engine/contagion.py`
- **Class**: `ContagionEngine`
- **Method**: `propagate(...) -> ContagionResult`

#### Sub-Phase A: Round-Based Credit Cascade (`contagion.py:165-230`)
1. **Round 0**: Trigger banks are marked `DEFAULTED` ($C \leftarrow 0$).
2. **Round $r \ge 1$ Loop**:
   - Queries `FinancialNetwork.get_creditors(failed_bank_id)`.
   - For each creditor $i$, calculates credit loss: $\Delta C_{i, \text{credit}} = E_{ij} \times (1 - R_{ij})$.
   - Deducts loss from capital: $C_i \leftarrow \max(0, C_i - \Delta C)$.
   - Evaluates Capital Adequacy Ratio: $\text{CAR}_i = C_i / \text{RWA}_i$.
   - If $\text{CAR}_i < 8.00\%$, marks bank as `DEFAULTED` (Cause: `COUNTERPARTY_LOSS`) to propagate in round $r+1$.
   - If $8.00\% \le \text{CAR}_i < \text{CAR}_{i, 0}$, marks bank as `DISTRESSED`.
   - Logs `ContagionEvent` to forensic event stream.
3. Halts when no new defaults occur.

#### Sub-Phase B: Liquidity Stress & Priority Fire-Sales (`contagion.py:270-340` & `assets.py`)
1. For each defaulting bank: Outflow demand $D_i = \lambda \times L_i$.
2. Cash is consumed first: $\text{Shortfall}_i = \max(0, D_i - \text{Cash}_i)$.
3. **Priority Queue Liquidation** (`assets.py`):
   - Iterates through `GOVERNMENT_BONDS` ($h=2\%$) $\to$ `CORPORATE_BONDS` ($h=10\%$) $\to$ `EQUITIES` ($h=25\%$).
   - Calculates gross sold volume: $\text{Gross Sold} = \min(A_k, \text{Shortfall} / (P_k \cdot (1 - h_k)))$.
   - Computes realized haircut loss: $\Delta C_{\text{realized}} = \text{Gross Sold} \times P_k \times h_k$.
   - Deducts sold volume from balance sheet holdings.
4. **Market Price Impact**:
   - Computes aggregate sales $V_k = \sum_i \text{Gross Sold}_{i, k}$.
   - Depreciates market price: $\Delta P_k / P_k = \min(0.70, \mu \alpha_k V_k)$.
5. **Mark-to-Market Revaluation**:
   - For all holding banks: $\Delta C_{i, \text{MTM}} = A_{i, k, \text{remaining}} \times (P_{\text{before}} - P_{\text{after}})$.
   - Evaluates if MTM losses cause secondary solvency breaches.

---

### Step 7: Metrics Aggregation & Reconciliation
- **File**: `backend/app/engine/results.py`
- **Data Structures**: `ContagionResult`, `SystemicMetrics`
- **Reconciliation Identity**:
  $$\text{Total Capital Loss} = \sum \text{Credit Losses} + \sum \text{Realized Haircut Losses} + \sum \text{MTM Losses}$$
- **DebtRank Calculation**:
  $$\text{DebtRank} = \frac{\text{Total Capital Loss}}{\sum_{i=1}^N C_i^{(0)}}$$

---

### Step 8: FastAPI Serialization & HTTP Response
- **File**: `backend/app/api/routes/scenarios.py`
- **Serialization**: Pydantic serializes `ScenarioResult` into JSON DTO matching `UnifiedScenarioResult` schema, returning HTTP 200 OK with `content-type: application/json`.

---

### Step 9: Frontend React Rendering
- **File**: `frontend/src/pages/ScenarioSimulationPage.tsx`
- **UI Updates**:
  - `MetricCard` displays Total Loss, Defaults, Shortfall, and DebtRank.
  - `Recharts` renders Channel Breakdown Waterfall (Credit vs Realized vs MTM).
  - `ContagionTimelinePage.tsx` renders step-by-step forensic event audit trail.
  - `NetworkExplorerPage.tsx` updates ReactFlow node border colors (Red for `DEFAULTED`, Amber for `DISTRESSED`).
