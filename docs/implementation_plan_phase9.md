# Phase 9 Implementation Plan: End-to-End Validation, Integration & Demo Readiness

## Executive Overview
The objective of Phase 9 is to rigorously validate, stress-test, and benchmark the complete **Financial Contagion & Systemic Risk Engine** stack (FastAPI backend + PostgreSQL / SQLAlchemy persistence + NetworkX topological graphs + deterministic dual-channel ContagionEngine + React/TypeScript Observatory frontend) as a cohesive, production-ready system.

Phase 9 does **not** introduce new financial algorithms, speculative metrics, or distributed infrastructure. Instead, it proves that all existing modules operate with mathematical consistency, strict contract alignment, sub-50ms latency, zero database mutation during stress scenarios, and seamless browser accessibility.

---

## Proposed Work Streams & Verification Plan

### Stream 1: Full-Stack Startup & Network Configuration Validation
1. **Backend Service Launch**:
   - Launch FastAPI with Uvicorn on port `8000`.
   - Verify health endpoints: `GET /health` and `GET /api/v1/health`.
2. **Frontend Service Launch**:
   - Launch Vite development server on port `5173`.
   - Verify Vite reverse proxy routes (`/api` and `/health`) forwarding to `http://127.0.0.1:8000`.
3. **CORS & Environment Configurations**:
   - Test allowed origins (`http://localhost:5173`, `http://127.0.0.1:5173`) receiving valid CORS headers (`Access-Control-Allow-Origin`).
   - Test disallowed origin (e.g. `http://malicious-origin.com`) receiving blocked CORS responses.
   - Test `VITE_API_BASE_URL` override behavior when pointing to custom API hosts.

---

### Stream 2: Automated End-to-End Browser Journey & Playwright Testing
1. **Playwright Integration**:
   - Setup Playwright E2E test suite in `frontend/e2e/`.
2. **User Journey Scenarios**:
   - **Journey A (Overview → Network → Drill-Down)**:
     - Open System Overview dashboard, verify KPI cards.
     - Navigate to Network Explorer, verify ReactFlow directed graph renders 5 nodes and 5 edges.
     - Click Bank E node, verify slide-over modal, click "Open Full Bank Profile", verify drill-down balance sheet and centrality metrics.
   - **Journey B (Scenario Simulator Dual-Channel Stress Run)**:
     - Navigate to Scenario Simulator.
     - Select Bank E as initial trigger.
     - Run 0% liquidity shock scenario (pure credit contagion).
     - Run 20% liquidity shock scenario (credit + asset fire-sales).
     - Run 40% liquidity shock scenario (severe fire-sale cascade).
     - Verify displayed loss breakdown chart, balance sheet ledger, and status badges update reactively.
   - **Journey C (Multi-Scenario Comparison)**:
     - Navigate to Scenario Comparison, trigger comparison across 0%, 20%, 40% shocks, verify side-by-side comparative table and Recharts comparison bars.
   - **Journey D (Rankings & Failure Impact)**:
     - Navigate to Systemic Rankings, verify 3 separate ranking tables (Impact, Centrality, Leverage).
     - Navigate to Failure Impact, simulate Bank E failure, verify DebtRank score.
   - **Journey E (Timeline & Mobile Drawer)**:
     - Navigate to Contagion Timeline, verify chronological sequence and filter by round/event type.
     - Test viewport resizing to `< 768px`, trigger mobile drawer hamburger toggle, verify keyboard `Escape` closing.

---

### Stream 3: API Contract & Pydantic Schema Verification
1. **Contract Integrity Tests**:
   - Add integration test suite `backend/tests/test_e2e_contracts.py` that validates all FastAPI endpoint responses against frontend TypeScript schema structures.
2. **Schema Verification Scope**:
   - `SystemOverviewResponse` vs `GET /api/v1/overview`
   - `NetworkGraphResponse` vs `GET /api/v1/analytics/network`
   - `BankSystemicProfileSchema` vs `GET /api/v1/analytics/banks/{id}`
   - `UnifiedScenarioResponse` vs `POST /api/v1/scenarios/run`
   - `MultiScenarioComparisonResponse` vs `POST /api/v1/scenarios/compare`
   - `ScenarioTimelineResponse` vs `POST /api/v1/scenarios/timeline`
   - `SystemicRankingsResponse` vs `GET /api/v1/analytics/rankings`
3. **Data Type & Boundary Checks**:
   - Ensure all monetary figures are Decimal-compatible strings formatted as `₹ Cr`.
   - Verify empty arrays, null fields, and 404/422 error payloads are properly handled.

---

### Stream 4: Financial Result Cross-Validation (Deterministic Benchmarks)
Validate that frontend-displayed results exactly match backend engine outputs for the canonical 5-bank network:

| Scenario | Trigger | Liquidity Shock | Expected Defaults | Expected Distressed | Loss Channels |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Benchmark A** | Bank E | 0.0000 (0%) | 1 (Bank E) | 0 | Pure credit losses |
| **Benchmark B** | Bank E | 0.2000 (20%) | 1 (Bank E) | 1 (Bank D) | Credit + Realized Fire-Sale Loss |
| **Benchmark C** | Bank E | 0.4000 (40%) | 2 (Bank E, D) | 0 | Credit + Fire-Sale + MTM Cascade |

*Note: Benchmarks are computed directly from the engine; zero numbers are hardcoded.*

---

### Stream 5: State Isolation & Database Immutability Testing
1. **Scenario Independence**:
   - Run Scenario A (0% shock) followed by Scenario B (40% shock).
   - Run Scenario B in isolation.
   - Assert that output for Scenario B is 100% bit-for-bit identical in both cases.
2. **Database Non-Mutation Assertions**:
   - Snapshot hash/checksum of `banks` and `exposures` tables prior to simulation suite.
   - Execute 50 randomized stress tests.
   - Re-snapshot database and verify zero record alterations, insertions, or deletions.

---

### Stream 6: Edge Case & Failure Testing
1. **Edge Case Scenarios**:
   - Empty/Zero exposure network (disconnected institutions).
   - Single-bank network (no counterparties).
   - 100% recovery rate (zero credit loss).
   - 0% recovery rate (maximum credit write-down).
   - 100% liquidity shock (complete deposit outflow).
   - Solvency threshold $\tau = 0.50$ (extreme regulatory requirement).
   - Invalid bank ID (`999999`) → HTTP 404 with standard error alert.
   - Backend offline / simulated network timeout → ErrorAlert with retry.

---

### Stream 7: Frontend UX, Accessibility & Performance Benchmarks
1. **UI & Usability Review**:
   - Inspect all 7 pages for loading skeletons/spinners, empty states, and numerical overflows.
   - Ensure color is not the single indicator of risk (badges combine status labels + pulse indicators + borders).
2. **Performance Latency**:
   - API latency benchmark: Assert `/api/v1/overview`, `/analytics/network`, and `/scenarios/run` execute in `< 50ms`.
   - Bundle size verification: Ensure production JavaScript chunks remain under `450 kB`.

---

### Stream 8: Synthetic Demo Mode & Documentation
1. **Demo Dataset**:
   - Clearly document the synthetic 5-bank network in `backend/app/database/fixtures.py` with explicit synthetic demo disclaimers.
2. **Documentation Deliverables**:
   - Create `docs/PHASE_9_E2E_VALIDATION.md` detailing all test results, execution logs, performance metrics, security audit, and pass/fail summary.

---

## Verification Execution Commands

```bash
# 1. Backend test suite & contract verification
.venv/bin/pytest -v

# 2. Frontend unit & component tests
npm test -- --run

# 3. Frontend production build
npm run build

# 4. End-to-end browser tests
npx playwright test
```
