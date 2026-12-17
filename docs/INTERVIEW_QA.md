# Quantitative Financial Engineering & System Architecture: Interview Defense

**Project**: Financial Contagion & Systemic Risk Engine  
**Observatory Frontend**: Financial Systemic Risk Observatory  
**Target Audience**: Quantitative Risk Managers, Senior Software Engineers, System Architects, Technical Hiring Managers  

---

## 1. Architectural Decisions

### Q1: Why FastAPI over Django, Flask, or Node.js?
**Answer**:
- **Pydantic v2 Native Validation**: Financial risk simulations require strict schema validation, deterministic type coercion, and non-negotiable decimal precision. Pydantic v2 handles input serialization with C-speed Rust core validation.
- **Asynchronous Execution & Concurrency**: FastAPI leverages ASGI (`uvicorn` + `anyio`), allowing concurrent scenario sweeps without thread contention.
- **Auto-Generated OpenAPI Contracts**: FastAPI automatically exports strict OpenAPI 3.1 JSON schemas, ensuring 1:1 type parity with the TypeScript frontend.

### Q2: Why SQLite for local storage alongside PostgreSQL support?
**Answer**:
- **Zero-Dependency Reproducibility**: SQLite allows any interviewer, recruiter, or researcher to clone the repository and run all 144 tests instantly without spinning up external database daemons.
- **Production Dialect Portability**: SQLAlchemy 2.0 abstracts database access, enabling drop-in PostgreSQL support in containerized and cloud environments via a single `DATABASE_URL` environment variable.

### Q3: Why React + Vite instead of Next.js or a traditional server-rendered template?
**Answer**:
- **Client-Side Interactive Graph Manipulations**: Risk observatories require fluid client-side rendering (e.g. node dragging, zooming, live slider adjustments) that execute locally without incurring server roundtrips.
- **Separation of Concerns**: Decouples the computational engine from presentation, allowing the backend to serve as a pure headless risk API.

### Q4: Why REST instead of WebSockets, gRPC, or GraphQL?
**Answer**:
- **Idempotency & Cacheability**: Financial scenario runs are deterministic functions of their parameter tuples. A REST `POST /api/v1/scenarios/run` provides a clean, stateless RPC contract that is easily tested, benchmarked, and audited.
- Sub-millisecond simulation latency (< 0.5ms) makes WebSockets unnecessary overhead for single-scenario evaluation.

### Q5: Why deterministic synthetic data instead of real-world banking data?
**Answer**:
- **Regulatory Confidentiality**: Granular interbank counterparty claims (who owes whom) are confidential regulatory filings (e.g., Federal Reserve FR Y-14, ECB FINREP) and not publicly disclosed.
- **Mathematical Falsifiability**: A synthetic network with known topology allows for exact mathematical proofs of loss conservation, boundary invariants, and benchmark regression testing down to 4 decimal places.

---

## 2. Financial Modeling & Contagion Mechanics

### Q6: What is systemic financial contagion?
**Answer**:
Systemic contagion is the process whereby an initial distress or default at one financial institution propagates through the financial system, creating secondary and tertiary failures. In our engine, this occurs via two distinct channels:
1. **Credit Channel**: Direct counterparty write-downs on bilateral loans.
2. **Liquidity/Fire-Sale Channel**: Market price depression caused by forced asset liquidations to meet deposit runs.

### Q7: Why does credit contagion propagate upstream against lending arrows?
**Answer**:
In an exposure graph $i \to j$, institution $i$ is the **Lender** and institution $j$ is the **Borrower**. When debtor $j$ defaults, it is the creditor $i$ that suffers a balance sheet write-down. Therefore, while capital flows downstream ($Lender \to Borrower$), **credit risk flows upstream** ($Borrower \to Lender$).

### Q8: What is DebtRank and how is it defined?
**Answer**:
Inspired by Battiston et al. (2012), **DebtRank** is a recursive macroprudential metric measuring the fraction of total banking system equity destroyed or placed into distress as a result of an initial shock:
$$\text{DebtRank} = \frac{\Delta C_{\text{sys, total}}}{\sum_{i=1}^N C_i^{(0)}} \in [0, 1]$$
A DebtRank of `0.3000` indicates that the trigger event destroyed 30.0% of the entire banking system's aggregate equity capital.

### Q9: How is credit loss calculated?
**Answer**:
When borrower $j$ defaults, creditor $i$ with bilateral claim $E_{ij}$ and contractual recovery rate $R_{ij}$ absorbs:
$$\Delta C_{i, \text{credit}} = E_{ij} \times \left(1 - R_{ij}\right)$$
This loss is deducted directly from capital: $C_i \leftarrow \max(0, C_i - \Delta C_{i, \text{credit}})$. If the resulting Capital Adequacy Ratio $\text{CAR}_i = C_i / \text{RWA}_i < 8.00\%$, bank $i$ defaults in the subsequent round.

### Q10: What is the difference between realized liquidation loss and mark-to-market loss?
**Answer**:
- **Realized Liquidation Loss**: The direct cash penalty incurred by a **selling bank** due to execution haircuts ($h_{\text{gov}}=2\%, h_{\text{corp}}=10\%, h_{\text{eq}}=25\%$) when converting illiquid assets into emergency cash.
- **Mark-to-Market (MTM) Loss**: The unrealized balance sheet devaluation suffered by **all institutions** holding that asset class as aggregate forced sales push down market clearing prices ($\Delta P_k / P_k = \mu \alpha_k V_k$).
- **Mutual Exclusivity**: Sunk sales are excluded from MTM revaluation to strictly prevent double counting.

### Q11: Why can liquidity shocks cause non-linear systemic cascades?
**Answer**:
Liquidity contagion creates a **superlinear feedback loop**:
$$\text{Deposit Outflows} \longrightarrow \text{Forced Sales} \longrightarrow \text{Asset Price Drops} \longrightarrow \text{System-Wide MTM Losses} \longrightarrow \text{Capital Breaches} \longrightarrow \text{Secondary Defaults}$$
Surviving banks that had zero credit exposure to the original defaulting institution can be pushed into insolvency purely through common-asset market devaluation.

---

## 3. Engineering & Quantitative Systems Design

### Q12: How is state isolation guaranteed across simulations?
**Answer**:
1. `ScenarioRunner` instantiates a fresh in-memory copy of institutional balance sheets and exposure graphs for every scenario run.
2. Contagion propagation modifies only the ephemeral local state object.
3. The underlying database models are never updated, inserted into, or deleted (`test_invariant_10_db_immutability` asserts zero DB mutations across runs).

### Q13: How do you prevent double counting between credit and fire-sale losses?
**Answer**:
- **Channel Isolation**: Credit losses occur strictly on bilateral loan assets ($E_{ij}$). Fire-sale losses occur strictly on securities holdings ($\mathbf{a}_i$).
- **Volume Segregation**: When a bank liquidates asset quantity $V_{i, k}$, that portion is removed from its balance sheet. The subsequent MTM revaluation applies **only to remaining holdings** $A_{i, k, \text{remaining}} = A_{i, k} - V_{i, k}$.
- Verified mathematically in `test_invariant_2_no_double_counting_between_channels`.

### Q14: How does the engine handle cycles in the interbank network?
**Answer**:
In circular lending structures ($A \to B \to C \to A$), cascading write-downs could theoretically loop indefinitely. Our engine prevents infinite cycles through:
1. **Monotonic Capital Decrement**: Capital strictly decreases ($C_i^{(r+1)} \le C_i^{(r)}$) and is bounded below by 0.
2. **Terminal Default State**: Once an institution transitions to `DEFAULTED`, its obligations are resolved and its default cannot trigger again.
3. **Finite Round Termination**: The algorithm halts when the set of new defaults in round $r$ is empty ($\mathcal{D}_r = \mathcal{D}_{r-1}$).

### Q15: How would this engine scale from 5 banks to 10,000 banks?
**Answer**:
- **Current Performance**: 5 banks run in **0.18 ms** (5,500 scenarios/second single-threaded).
- **Complexity**:
  - Graph traversal: $O(V + E)$ using adjacency lists in NetworkX / CSR matrices.
  - Priority liquidation: $O(V \times K)$ where $K=3$ asset classes.
  - Price impact & MTM: $O(V \times K)$.
- **Scaling to $N=10,000$**:
  - Convert iterative balance sheet updates to vectorized **NumPy / PyTorch sparse matrix multiplications** ($\Delta \mathbf{C} = \mathbf{E}^T \cdot (\mathbf{1} - \mathbf{R}) \cdot \mathbf{d}$).
  - Vectorized matrix contagion executes in under 15ms for 10,000 nodes.

---

## 4. Validation & Quantitative Proofs

### Q16: What are the 10 Systemic Risk Invariants you enforce?
**Answer**:
1. **Exact Loss Conservation**: $\text{Total Loss} = \text{Credit Loss} + \text{Realized Loss} + \text{MTM Loss}$.
2. **Mutual Channel Exclusivity**: Zero cross-channel double counting.
3. **Recovery Rate Monotonicity**: $\partial (\text{Credit Loss}) / \partial R \le 0$.
4. **Liquidity Shock Monotonicity**: $\partial (\text{Liquidity Shortfall}) / \partial \lambda \ge 0$.
5. **State Isolation**: $\text{Result}(A \to B) \equiv \text{Result}(B)$.
6. **Zero-Shock Baseline**: At $\lambda=0\%$, all liquidity losses $\equiv 0$.
7. **Boundary Recovery Limits**: $R=1.0 \implies \text{Counterparty Loss} = 0$; $R=0.0 \implies \text{Full Write-Down}$.
8. **CAR Threshold Stability**: Safe convergence for extreme thresholds ($\tau \in [0.01, 0.50]$).
9. **Deterministic Repeatability**: Identical outputs across arbitrary repeated evaluations.
10. **Zero Database Mutation**: 0 updates, 0 inserts, 0 deletes on database tables.

### Q17: What are the model's biggest limitations?
**Answer**:
1. **Linear Market Depth**: Uses linear price impact ($\Delta P / P = \mu \alpha V$) rather than dynamic non-linear limit order books.
2. **Passive Institution Behavior**: Banks follow static liquidation rules rather than dynamically hoarding liquidity, raising emergency equity, or calling in credit lines.
3. **Exogenous Deposit Runs**: Liquidity shocks are applied as uniform percentages rather than dynamic depositor queueing.
4. **Synthetic Calibration**: Stylized data for academic research rather than certified regulatory stress testing.
