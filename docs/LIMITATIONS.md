# Model Scope, Assumptions & Limitations

**Project**: Financial Contagion & Systemic Risk Engine  
**Module**: Quantitative Systemic Risk & Macroprudential Analytics  
**Document**: Architectural & Academic Limitations Disclosure  

---

## 1. Synthetic Network vs Real Regulatory Data
- **Synthetic Data Disclaimer**: All institutions (Bank A..E), balance sheets, and exposure links are stylized synthetic test networks designed for deterministic mathematical verification.
- **Absence of Supervisory Regulatory Filings**: Real-world systemic risk monitoring relies on confidential supervisory datasets (e.g., Federal Reserve FR Y-14, ECB FINREP/COREP, RBI Form VIII). The model's synthetic data does not represent actual bank solvency or interbank liabilities.

---

## 2. Structural & Modeling Limitations

### A. Asset Price Impact Function
- **Linear Elasticity Approximation**: The engine uses linear market depth ($\Delta P / P = \mu \alpha V$), which approximates price impact during moderate liquidations. During extreme market dislocations, illiquidity behaves with convex, non-linear slippage and market-maker withdrawal.
- **Homogeneous Market Depth**: Asset depths ($D_{\text{gov}} = 50,000$, $D_{\text{corp}} = 20,000$, $D_{\text{eq}} = 10,000$) are static parameters rather than time-varying order book dynamics.

### B. Static Liquidity Outflow Assumption
- **Proportional Deposit Runs**: Deposit outflow shock $\lambda \times L_i$ is applied homogeneously across all institutions. In reality, depositors differentiate between healthy and troubled institutions (flight to quality).
- **Zero Interbank Repo Substitution**: The model assumes banks must sell assets immediately rather than accessing central bank discount window facilities, standing repo lines, or emergency liquidity assistance (ELA).

### C. Absence of Strategic Endogenous Behavior
- **Passive Balance Sheet Management**: Institutions follow rigid deterministic rules. In actual crises, banks dynamically adjust by hoarding liquidity, calling in credit lines, raising emergency equity, or halting interbank lending before regulatory breach.

### D. Deterministic Mechanics vs Macroeconomic Stochastics
- The engine implements deterministic cascade mechanics. It does not model correlated macroeconomic shocks (e.g. interest rate spikes, GDP contractions, sovereign debt crises) or stochastic recovery rate distributions.

### E. Topological Metric Limits
- **PageRank in Credit Graphs**: Standard graph centrality measures follow directed edge paths. In credit networks, systemic risk flows upstream to lenders rather than downstream to borrowers. As a result, PageRank alone is an insufficient predictor of systemic fragility without bilateral debt weighting.

---

## 3. Regulatory Disclaimer
> [!CAUTION]
> This software is a research and educational prototype designed to demonstrate multi-channel contagion mechanics and macroprudential visualization. It is **NOT** a certified regulatory capital calculator (e.g. Basel III Pillar 1 / CCAR / EBA Stress Test) and should not be used as the sole basis for investment decisions or commercial risk underwriting.
