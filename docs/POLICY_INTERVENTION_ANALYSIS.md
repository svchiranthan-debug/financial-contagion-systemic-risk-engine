# Policy Intervention & Systemic Resilience Experiment

**Research Question**: Which prudential policy intervention most effectively mitigates cascade default contagion and market fire-sale losses in a stressed interbank network?

**Test Scenario**: Bank E Trigger Default + 20% Systemic Liquidity Outflow Demand  
**Target System**: Synthetic 5-Bank Interbank Network  
**Baseline Systemic Outcome**: 5 Defaults (100% Insolvency), Total Capital Loss: **₹1,440.47 Cr**, Systemic DebtRank: **43.65%**.

> [!NOTE]
> This analysis is conducted on a synthetic 5-bank network for structural comparison. It demonstrates theoretical contagion mechanics rather than real-world central bank policy prescriptions.

---

## 1. Experimental Policy Interventions Comparison Matrix

| Policy Intervention Scheme | Additional Defaults | Distressed Banks | Counterparty Credit Loss | Realized Liquidation Loss | Mark-to-Market Loss | Total Systemic Loss | Loss Reduction vs Baseline | Systemic DebtRank |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BASELINE (No Intervention)** | **5 Defaults** | **0** | **₹990.00 Cr** | **₹31.43 Cr** | **₹419.04 Cr** | **₹1,440.47 Cr** | **0.0%** | **43.65%** |
| Capital Buffer (+10%) | 4 Defaults | 1 | ₹990.00 Cr | ₹31.43 Cr | ₹419.04 Cr | ₹1,440.47 Cr | 0.0% (Loss capped) | 39.68% |
| **Capital Buffer (+20%)** | **1 Default (Trigger)** | **4** | **₹240.00 Cr** | **₹14.69 Cr** | **₹201.85 Cr** | **₹456.54 Cr** | **-68.31% (Cliff)** | **11.53%** |
| Capital Buffer (+30%) | 1 Default (Trigger) | 4 | ₹240.00 Cr | ₹14.69 Cr | ₹201.85 Cr | ₹456.54 Cr | -68.31% | 10.64% |
| Liquidity Buffer (+10% Cash) | 5 Defaults | 0 | ₹990.00 Cr | ₹22.45 Cr | ₹300.55 Cr | ₹1,313.00 Cr | -8.85% | 39.79% |
| Liquidity Buffer (+20% Cash) | 5 Defaults | 0 | ₹990.00 Cr | ₹13.47 Cr | ₹180.88 Cr | ₹1,184.35 Cr | -17.78% | 35.89% |
| Liquidity Buffer (+30% Cash) | 4 Defaults | 1 | ₹990.00 Cr | ₹7.55 Cr | ₹101.14 Cr | ₹1,098.69 Cr | -23.73% | 33.29% |
| Interbank Exposure Cut (-10%) | 5 Defaults | 0 | ₹891.00 Cr | ₹31.43 Cr | ₹419.04 Cr | ₹1,341.47 Cr | -6.87% | 40.65% |
| Interbank Exposure Cut (-20%) | 5 Defaults | 0 | ₹792.00 Cr | ₹31.43 Cr | ₹419.04 Cr | ₹1,242.47 Cr | -13.75% | 37.65% |
| Interbank Exposure Cut (-30%) | 4 Defaults | 1 | ₹693.00 Cr | ₹31.43 Cr | ₹419.04 Cr | ₹1,143.47 Cr | -20.62% | 34.65% |

---

## 2. Core Empirical Findings

### A. Non-Linear Resilience Cliff with Capital Buffers
- A **+10% capital buffer** is insufficient to prevent Bank B from breaching $\tau = 8\%$; cascade continues.
- A **+20% capital buffer** creates a decisive **non-linear tipping point**:
  - Bank B's post-shock capital ($720 - 240 = 480$) maintains $\text{CAR}_B = 480 / 5000 = 9.60\% > 8.00\%$.
  - **Cascade halts at Round 1**.
  - Banks A, C, and D suffer **zero credit loss**.
  - Systemic loss drops by **68.3%** from ₹1,440.47 Cr to **₹456.54 Cr**.

### B. Liquidity Buffers Dampen Fire-Sale Losses Linearly
- Increasing cash reserves reduces the liquidity shortfall and lowers forced asset sales.
- However, cash reserves do **not** absorb credit losses from bad counterparty debt. Therefore, credit losses remain ₹990.00 Cr across all liquidity buffer levels.

### C. Bilateral Exposure Limits Limit Credit Contagion
- A 30% reduction in interbank lending reduces direct credit losses from ₹990 Cr to ₹693 Cr ($-30\%$).
- However, unless exposures are cut sufficiently to prevent the first intermediary (Bank B) from defaulting, secondary cascades still trigger.

---

## 3. Policy Recommendation Synthesis

```text
+------------------------------------------------------------------------------------------------+
|  Rank 1: Capital Adequacy Buffers (+20%)                                                       |
|  - Halts systemic cascade at the first intermediary node.                                      |
|  - Eliminates secondary and tertiary credit contagion completely (-68.3% total loss).          |
+------------------------------------------------------------------------------------------------+
|  Rank 2: Liquidity Buffers (+30% Cash)                                                         |
|  - Directly suppresses forced asset liquidations and prevents mark-to-market spirals.          |
+------------------------------------------------------------------------------------------------+
|  Rank 3: Large Exposure Framework (-30% Interbank Claims)                                      |
|  - Linearly shrinks counterparty credit write-downs.                                           |
+------------------------------------------------------------------------------------------------+
```
