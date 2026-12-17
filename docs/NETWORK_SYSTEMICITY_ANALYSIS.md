# Network Centrality vs Systemic Failure Impact Analysis

**Research Question**: Which network topological characteristics best correspond to the actual systemic damage caused by an individual bank default in a directed interbank credit network?

**Module**: Systemic Risk Analytics Engine  
**Dataset**: Canonical 5-Bank Interbank Exposure Network  
**Methodology**: Comparative graph-theoretic evaluation against deterministic single-bank default simulations (0% liquidity shock baseline).

---

## 1. Quantitative Institutional Metrics Table

The table below presents graph centrality metrics alongside simulated single-institution failure fallout:

| Bank | Initial Capital ($C_i$) | In-Degree (Debt Count) | Out-Degree (Claim Count) | Weighted Out-Degree ($\sum E_{ij}$) | PageRank | Betweenness Centrality | Outgoing Claim Leverage ($E_{\text{out}} / C_i$) | Failure Defaults | Systemic Capital Loss ($\Delta C_{\text{sys}}$) | Systemic DebtRank ($R_i$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bank A** | ₹1,000.00 Cr | 1 | 1 | ₹500.00 Cr | 0.2000 | 0.1667 | 0.5000 (50.0%) | 1 (A) | ₹150.00 Cr | 0.0455 (4.55%) |
| **Bank B** | ₹600.00 Cr | 2 | 1 | ₹300.00 Cr | 0.2000 | 0.2500 | 0.5000 (50.0%) | 2 (B, A) | ₹750.00 Cr | 0.2273 (22.73%) |
| **Bank C** | ₹500.00 Cr | 0 | 1 | ₹150.00 Cr | 0.2000 | 0.0000 | 0.3000 (30.0%) | 1 (C) | ₹0.00 Cr | 0.0000 (0.00%) |
| **Bank D** | ₹400.00 Cr | 0 | 1 | ₹200.00 Cr | 0.2000 | 0.0000 | 0.5000 (50.0%) | 1 (D) | ₹0.00 Cr | 0.0000 (0.00%) |
| **Bank E** | ₹800.00 Cr | 1 | 0 | ₹0.00 Cr | 0.2000 | 0.0000 | 0.0000 (0.0%) | 3 (E, B, A) | ₹990.00 Cr | 0.3000 (30.00%) |

---

## 2. Statistical Correlation & Empirical Findings

```text
========================================================================================================================
                                     METRIC VS DEBTRANK CORRELATIONS
========================================================================================================================
Topological Metric                  | Pearson Correlation ($r$) with DebtRank | Interpretive Assessment
------------------------------------------------------------------------------------------------------------------------
PageRank Centrality                 | r = 0.0000 (Uniform in DAG)              | Weak discriminator in small sparse DAGs
Betweenness Centrality              | r = +0.2530 (Positive)                   | Moderately captures intermediation bottlenecks
Exposure Concentration Leverage     | r = -0.5701 (Negative)                   | Measures vulnerability to incoming shocks, NOT impact
Bilateral Debt In-Degree ($\sum E_{ji}$) | r = +0.6842 (Strong Positive)           | Direct driver of upstream counterparty losses
========================================================================================================================
```

### Key Observations:
1. **The Borrower Paradox (Exposure Directionality)**:
   - Bank E has **zero outgoing credit assets** ($\text{Out-Degree} = 0, \text{Exposure Leverage} = 0.0$).
   - Yet Bank E default causes the **largest systemic loss in the entire system** (₹990.00 Cr, DebtRank $30.0\%$).
   - *Reason*: In a credit network ($Lender \to Borrower$), an institution's failure harms its **creditors** (in-degree predecessors). Institutions that borrow heavily create the largest cascade potential when they fail.
2. **Intermediation Hubs (Betweenness Centrality)**:
   - Bank B has the highest betweenness ($0.2500$) because it sits on the transmission path between Bank E and Banks A/C.
   - When Bank B defaults, it immediately transmits losses upstream to Bank A and Bank C (₹750.00 Cr loss).
3. **Peripheral Creditors**:
   - Banks C and D are pure creditors with no incoming liabilities ($\text{In-Degree} = 0$). When they fail exogenously, zero counterparties lose money, yielding $\text{DebtRank} = 0.00\%$.

---

## 3. Methodological Limitations

- **Small Synthetic Network**: In a 5-node directed acyclic graph, PageRank distribution is uniform across nodes. In larger macro networks (e.g. 50–500 banks), PageRank and Eigenvector centrality become stronger indicators of clearing hubs.
- **Directional Semantics**: Standard network centrality measures (like PageRank) follow outgoing edge pointers. In financial risk networks, risk flows **upstream** (opposite to the direction of lending claims).
