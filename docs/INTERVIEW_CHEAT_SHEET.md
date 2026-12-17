# Interview Cheat Sheet: 30 Categorized Technical Q&As

---

## 1. Financial Mathematics

### Q1: What is the exact mathematical equation for credit write-downs?
**Answer**: When debtor $j$ defaults, creditor $i$ holding exposure $E_{ij}$ with recovery rate $R_{ij}$ absorbs:
$$\Delta C_{i, \text{credit}} = E_{ij} \times (1 - R_{ij})$$

### Q2: What is the exact formula for DebtRank?
**Answer**: The fraction of total initial banking system capital lost or placed into distress:
$$\text{DebtRank} = \frac{\Delta C_{\text{sys, total}}}{\sum_{k=1}^N C_k^{(0)}} \in [0, 1]$$

### Q3: How is Capital Adequacy Ratio ($\text{CAR}$) calculated?
**Answer**: $\text{CAR}_i = \frac{C_i}{\text{RWA}_i}$. If $\text{CAR}_i < 8.00\%$, the bank is legally insolvent and transitions to `DEFAULTED`.

### Q4: How is gross asset sales calculated from a cash shortfall?
**Answer**: Because asset $k$ has execution haircut $h_k$, selling gross quantity $S$ yields cash $S \cdot P_k \cdot (1 - h_k)$. To cover remaining shortfall $\Omega$:
$$\text{Gross Sold}_{i, k} = \min\left(A_{i, k}, \frac{\Omega}{P_k \times (1 - h_k)}\right)$$

### Q5: How is linear asset price depression modeled?
**Answer**: $\frac{\Delta P_k}{P_k} = \min\left(0.70, \mu \times \alpha_k \times \sum_i \text{Gross Sold}_{i, k}\right)$, where $\alpha_{\text{gov}} = 1/50000, \alpha_{\text{corp}} = 1/20000, \alpha_{\text{eq}} = 1/10000$.

---

## 2. Python & Backend Architecture

### Q6: Why did you use Python's `Decimal` instead of standard `float`?
**Answer**: Financial accounting requires exact conservation laws ($\text{Total} = \text{Credit} + \text{Haircut} + \text{MTM}$). Standard IEEE 754 floats suffer from binary rounding accumulation errors. `Decimal` provides exact fixed-point precision to 28 digits.

### Q7: Why FastAPI over Flask or Django?
**Answer**: Native Pydantic v2 validation with C-speed Rust core, auto-generated OpenAPI 3.1 contracts for the frontend, and high-performance asynchronous ASGI support.

### Q8: How is simulation state isolation achieved without database rollback overhead?
**Answer**: `ScenarioRunner` clones database models into ephemeral in-memory dictionary data structures. The simulation runs entirely in RAM with zero database mutations (`test_invariant_10`).

---

## 3. Algorithms & State Machine

### Q9: How does the contagion engine terminate?
**Answer**: Contagion runs in discrete rounds $r=0, 1, 2, \dots$. It halts at round $r^*$ when the set of newly defaulted banks is empty ($\mathcal{D}_{r^*} = \mathcal{D}_{r^*-1}$).

### Q10: What is the priority order of asset sales and why?
**Answer**: `Government Bonds` (2% haircut) $\to$ `Corporate Bonds` (10% haircut) $\to$ `Equities` (25% haircut). This reflects standard banking liquidity management (LCR Level 1 HQLA first).

### Q11: How do you prevent double counting between realized liquidation losses and MTM losses?
**Answer**: Liquidated asset volumes are deducted from balance sheets immediately. The subsequent MTM price drop is applied strictly to **remaining holdings**, never to sunk sales.

---

## 4. Graph Theory & Network Topology

### Q12: Why is the graph directed from Lender to Borrower?
**Answer**: Edge $(i \to j)$ represents a contractual asset claim where institution $i$ is the creditor and institution $j$ is the debtor.

### Q13: Why does credit risk propagate upstream against edge direction?
**Answer**: Capital flows downstream ($Lender \to Borrower$), but when a borrower defaults, the financial loss is suffered by the lender ($Borrower \to Lender$).

### Q14: Why did standard PageRank fail to correlate with systemic failure impact?
**Answer**: In sparse credit graphs, sink nodes like Bank E have out-degree 0 (they don't lend), giving them low PageRank. But Bank E has high debt liabilities (in-degree), causing massive cascade damage when it fails ($r = +0.68$ correlation with debt in-degree).

---

## 5. Testing & Verification

### Q15: What are the 10 Systemic Invariants you test?
**Answer**: (1) Loss conservation, (2) Channel mutual exclusivity, (3) Recovery monotonicity, (4) Liquidity monotonicity, (5) State isolation, (6) Zero-shock baseline, (7) Boundary recovery rates ($R=0, 1$), (8) Regulatory threshold stability, (9) Deterministic repeatability, and (10) Database immutability.

### Q16: How many tests are in the test suite and what is the pass rate?
**Answer**: **144 total tests (124 Pytest backend + 20 Vitest frontend)** with a **100% pass rate**.

---

## 6. API Design & Security

### Q17: How are API request payloads validated?
**Answer**: Pydantic v2 schemas (`ScenarioExecutionRequest`) enforce bounds: $R \in [0, 1]$, $\lambda \in [0, 1]$, $\tau \in [0, 1]$, and non-empty initial default ID lists.

### Q18: How is CORS secured in production?
**Answer**: Wildcard `*` is disallowed. `BACKEND_CORS_ORIGINS` in `backend/app/core/config.py` strictly whitelists authorized frontend origin domains.

---

## 7. Frontend Observatory Architecture

### Q19: Why React 18 + Vite over server-rendered pages?
**Answer**: Risk analytics requires fluid client-side interactive manipulations (ReactFlow node dragging, live parameter sliders, multi-scenario comparisons) without incurring server roundtrips.

### Q20: How are vendor bundles optimized in Vite?
**Answer**: Rollup `manualChunks` splits vendor dependencies into separate cached bundles (`vendor-charts` 424 kB, `vendor-react` 143 kB, `vendor-flow` 132 kB), eliminating bundle size warnings.

---

## 8. Performance & Scalability

### Q21: What is the measured performance of your engine?
**Answer**:
- **Measured Fact**: A full 5-bank dual-channel scenario simulation executes in **0.144 ms to 0.225 ms** on single-threaded Python (~5,000 scenarios/second).
- **Theoretical Scaling**: To scale to 10,000 banks, iterative round loops would be replaced by vectorized sparse matrix multiplications ($\Delta \mathbf{C} = \mathbf{E}^T (\mathbf{1} - \mathbf{R}) \mathbf{d}$) using NumPy/CSR matrices.

### Q22: What is the computational time complexity?
**Answer**: $O(R \cdot (V + E) + V \cdot K)$, bounded by $O(V + E)$ where $R \le V$ is contagion rounds and $K=3$ is asset classes. Linear in graph size.

---

## 9. Deployment Packaging & CI/CD

### Q23: How is the application containerized?
**Answer**:
- Backend: Multi-stage `python:3.12-slim` running as non-root `appuser` (UID 1001) with curl healthchecks.
- Frontend: Multi-stage `node:20-alpine` builder $\to$ `nginx:alpine` runner with SPA reverse proxying.
- Orchestration: `docker-compose.yml` orchestrates backend (`:8000`) and frontend (`:80`).

### Q24: What does the GitHub Actions CI workflow run?
**Answer**: Runs backend Pytest (124 tests), invariant tests, research experiments, frontend Vitest (20 tests), and production bundle builds on every PR/push.

---

## 10. Academic Scope & Limitations

### Q25: Why is this labeled as synthetic demonstration software?
**Answer**: True regulatory capital models require confidential regulatory filings (FR Y-14), dynamic limit order book depth, and central bank discount window liquidity lines. Our platform is a deterministic research and pedagogical observatory demonstrating multi-channel contagion mechanics.

### Q26: What is the non-linear tipping point discovered in policy experiments?
**Answer**: Under Bank E default + 20% shock, a **+20% capital buffer reduces systemic loss by $-68.31\%$** (from ₹1,440.47 Cr to ₹456.54 Cr) because it keeps intermediary Bank B above 8.00% CAR, extinguishing the cascade at Round 1.
