# Canonical Regression Benchmarks

**System**: Financial Contagion & Systemic Risk Engine  
**Module**: Core Contagion & Liquidity Propagation Engine  
**Version**: 1.0 (Phase 10 Baseline Freeze)  
**Status**: CANONICALLY FROZEN FOR REGRESSION TESTING  

---

## 1. Executive Purpose & Scope

This document establishes the official mathematical benchmark for the **Financial Contagion & Systemic Risk Engine**. Any future modification to the codebase must be evaluated against these exact values to prevent silent mathematical drift or regression.

---

## 2. Canonical 5-Bank Network Specification

The canonical network topology is defined in [`backend/tests/test_network_fixtures.py`](../backend/tests/test_network_fixtures.py) via `get_deterministic_5bank_network()`.

### A. Institutional Balance Sheets ($C_i, A_i, L_i, \text{Cash}_i, \text{RWA}_i$)
All figures are denominated in **INR Crores (₹ Cr)** with Decimal arithmetic:

| Institution | Capital ($C_i$) | Total Assets ($A_i$) | Total Liabilities ($L_i$) | Cash Reserve | RWA | Initial CAR ($\tau_i = C_i / \text{RWA}_i$) | Initial Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bank A** (ID: 1) | ₹1,000.00 Cr | ₹10,000.00 Cr | ₹9,000.00 Cr | ₹1,500.00 Cr | ₹8,000.00 Cr | 12.50% | ACTIVE |
| **Bank B** (ID: 2) | ₹600.00 Cr | ₹6,000.00 Cr | ₹5,400.00 Cr | ₹800.00 Cr | ₹5,000.00 Cr | 12.00% | ACTIVE |
| **Bank C** (ID: 3) | ₹500.00 Cr | ₹5,000.00 Cr | ₹4,500.00 Cr | ₹600.00 Cr | ₹4,000.00 Cr | 12.50% | ACTIVE |
| **Bank D** (ID: 4) | ₹400.00 Cr | ₹4,000.00 Cr | ₹3,600.00 Cr | ₹500.00 Cr | ₹3,000.00 Cr | 13.33% | ACTIVE |
| **Bank E** (ID: 5) | ₹800.00 Cr | ₹8,000.00 Cr | ₹7,200.00 Cr | ₹1,000.00 Cr | ₹6,000.00 Cr | 13.33% | ACTIVE |
| **SYSTEM TOTAL** | **₹3,300.00 Cr**| **₹33,000.00 Cr**| **₹29,700.00 Cr**| **₹4,400.00 Cr**| **₹26,000.00 Cr**| **12.69% (Avg)**| **5 ACTIVE** |

### B. Directed Interbank Lending Exposures ($Lender \to Borrower$)

| Claim ID | Creditor (Lender) | Debtor (Borrower) | Claim Amount ($E_{ij}$) | Recovery Rate ($R_{ij}$) | Loss Given Default ($1 - R_{ij}$) | Max Unrecovered Loss |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| $E_1$ | **Bank B** (ID: 2) | **Bank E** (ID: 5) | ₹300.00 Cr | 0.2000 (20%) | 0.8000 (80%) | ₹240.00 Cr |
| $E_2$ | **Bank A** (ID: 1) | **Bank B** (ID: 2) | ₹500.00 Cr | 0.1000 (10%) | 0.9000 (90%) | ₹450.00 Cr |
| $E_3$ | **Bank C** (ID: 3) | **Bank B** (ID: 2) | ₹150.00 Cr | 0.0000 (0%) | 1.0000 (100%) | ₹150.00 Cr |
| $E_4$ | **Bank D** (ID: 4) | **Bank A** (ID: 1) | ₹200.00 Cr | 0.2500 (25%) | 0.7500 (75%) | ₹150.00 Cr |
| **TOTAL** | — | — | **₹1,150.00 Cr** | — | — | **₹990.00 Cr** |

### C. Regulatory & Market Liquidity Parameters
- **Regulatory Solvency Adequacy Threshold**: $\tau_{\text{reg}} = 0.0800$ ($8.00\%$ CAR).
- **Asset Classes & Haircuts**:
  - `GOVERNMENT_BONDS` (Priority 1): Haircut $h_{\text{gov}} = 2.0\%$, Market Depth $D_{\text{gov}} = \text{₹50,000 Cr}$, Max Price Impact $70\%$.
  - `CORPORATE_BONDS` (Priority 2): Haircut $h_{\text{corp}} = 10.0\%$, Market Depth $D_{\text{corp}} = \text{₹20,000 Cr}$, Max Price Impact $70\%$.
  - `EQUITIES` (Priority 3): Haircut $h_{\text{eq}} = 25.0\%$, Market Depth $D_{\text{eq}} = \text{₹10,000 Cr}$, Max Price Impact $70\%$.

---

## 3. Canonical Trigger Shock & Propagation Benchmarks

**Initial Trigger Shock**: Bank E (ID: 5) fails exogenously at Round 0 ($C_E \to 0$).

### A. Benchmark 1: Pure Credit Contagion (0% Liquidity Shock)
- **Scenario Parameters**: `initial_default_bank_ids = [5]`, `liquidity_shock_ratio = 0.0000`.
- **Transmission Mechanism**:
  - **Round 0**: Bank E defaults ($C_E = 0$).
  - **Round 1**: Bank B loses $300 \times (1 - 0.20) = \text{₹240 Cr}$. $C_B \to 360$, $\text{CAR}_B = 360/5000 = 7.20\% < 8.00\% \implies$ **Bank B defaults**.
  - **Round 2**:
    - Bank A loses $500 \times (1 - 0.10) = \text{₹450 Cr}$. $C_A \to 550$, $\text{CAR}_A = 550/8000 = 6.875\% < 8.00\% \implies$ **Bank A defaults**.
    - Bank C loses $150 \times (1 - 0.00) = \text{₹150 Cr}$. $C_C \to 350$, $\text{CAR}_C = 350/4000 = 8.75\% > 8.00\% \implies$ **Bank C Distressed**.
  - **Round 3**:
    - Bank D loses $200 \times (1 - 0.25) = \text{₹150 Cr}$. $C_D \to 250$, $\text{CAR}_D = 250/3000 = 8.33\% > 8.00\% \implies$ **Bank D Distressed**.
  - **Round 4**: Cascade terminates (no new failures).

```text
========================================================================================================================
CANONICAL BENCHMARK 1 (0% LIQUIDITY SHOCK):
- Defaulted Institutions       : 3 (Bank E, Bank B, Bank A)
- Distressed Institutions      : 2 (Bank C, Bank D)
- Affected Institutions Count  : 4 Creditors + 1 Initial Trigger = 5
- Total Propagation Rounds     : 4 Rounds
- Total Counterparty Credit Loss: ₹990.0000 Cr
- Realized Liquidation Haircut : ₹0.0000 Cr
- Mark-to-Market Loss          : ₹0.0000 Cr
- Total Systemic Capital Loss  : ₹990.0000 Cr
- Systemic DebtRank Score      : 0.3000 (30.0000%)
========================================================================================================================
```

---

### B. Benchmark 2: Dual-Channel Contagion (20% Liquidity Shock)
- **Scenario Parameters**: `initial_default_bank_ids = [5]`, `liquidity_shock_ratio = 0.2000`.
- **Transmission Mechanism**:
  - Deposit outflow demand exhausts available cash and forces asset liquidations.
  - Linear price depreciation on securities induces mark-to-market losses on all holding institutions.

```text
========================================================================================================================
CANONICAL BENCHMARK 2 (20% LIQUIDITY SHOCK):
- Defaulted Institutions       : 5 (Bank A, Bank B, Bank C, Bank D, Bank E)
- Distressed Institutions      : 0
- Total Liquidity Shortfall    : ₹1,540.0000 Cr
- Gross Forced Asset Sales     : ₹1,591.2968 Cr
- Realized Liquidation Haircut : ₹31.4286 Cr
- Mark-to-Market Loss          : ₹419.0412 Cr
- Counterparty Credit Loss     : ₹990.0000 Cr
- Total Systemic Capital Loss  : ₹1,440.4697 Cr
- Systemic DebtRank Score      : 0.4365 (43.6506%)
- Loss Reconciliation Precision: 100.0000% Exact (₹990.0000 + ₹31.4286 + ₹419.0412 = ₹1,440.4697 Cr)
========================================================================================================================
```

---

### C. Benchmark 3: Severe Fire-Sale Cascade (40% Liquidity Shock)
- **Scenario Parameters**: `initial_default_bank_ids = [5]`, `liquidity_shock_ratio = 0.4000`.

```text
========================================================================================================================
CANONICAL BENCHMARK 3 (40% LIQUIDITY SHOCK):
- Defaulted Institutions       : 5 (All 5 Banks Default)
- Distressed Institutions      : 0
- Total Liquidity Shortfall    : ₹7,480.0000 Cr
- Gross Forced Asset Sales     : ₹8,136.6471 Cr
- Realized Liquidation Haircut : ₹152.6531 Cr
- Mark-to-Market Loss          : ₹1,413.1437 Cr
- Counterparty Credit Loss     : ₹990.0000 Cr
- Total Systemic Capital Loss  : ₹2,555.7968 Cr
- Systemic DebtRank Score      : 0.7745 (77.4484%)
- Loss Reconciliation Precision: 100.0000% Exact (₹990.0000 + ₹152.6531 + ₹1,413.1437 = ₹2,555.7968 Cr)
========================================================================================================================
```

---

## 4. Explicit Clarification on Test Mock Numbers

> [!IMPORTANT]
> The numbers **₹800.00 Cr / ₹1,245.50 Cr / ₹1,591.30 Cr** that appeared in certain Phase 8/9 component UI mock fixtures were **isolated synthetic mock payloads** created solely for checking frontend rendering of currency commas.
>
> They are **NOT** the benchmark of the financial contagion engine. The numbers above (₹990.0000 Cr, ₹1,440.4697 Cr, ₹2,555.7968 Cr) are the **sole authoritative canonical benchmarks**.
