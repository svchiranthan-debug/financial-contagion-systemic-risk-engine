# Canonical Benchmark Walkthrough: Bank E Trigger Scenarios

**Project**: Financial Contagion & Systemic Risk Engine  
**Network**: Deterministic 5-Bank Interbank Credit Network (`backend/tests/test_network_fixtures.py`)  
**Trigger Entity**: Bank E (Bank ID: 5, Initial Capital: ₹800.00 Cr, Total Assets: ₹8,000.00 Cr, Liabilities: ₹7,200.00 Cr, Cash: ₹1,000.00 Cr, RWA: ₹6,000.00 Cr)  
**Total System Initial Capital**: ₹3,300.0000 Cr ($1000 + 600 + 500 + 400 + 800$)  

---

## 1. Network Baseline Fixtures & Interbank Claims

```text
+─────────────+──────────────+─────────────+──────────────+─────────────+──────────────+──────────────+
| Bank Name   | Initial Cap  | Total Assets| Liabilities  | Cash        | RWA          | Initial CAR  |
+─────────────+──────────────+─────────────+──────────────+─────────────+──────────────+──────────────+
| Bank A      | ₹1,000.00 Cr | ₹10,000.00Cr| ₹9,000.00 Cr | ₹1,500.00 Cr| ₹8,000.00 Cr | 12.5000%     |
| Bank B      | ₹600.00 Cr   | ₹6,000.00 Cr| ₹5,400.00 Cr | ₹800.00 Cr  | ₹5,000.00 Cr | 12.0000%     |
| Bank C      | ₹500.00 Cr   | ₹5,000.00 Cr| ₹4,500.00 Cr | ₹600.00 Cr  | ₹4,000.00 Cr | 12.5000%     |
| Bank D      | ₹400.00 Cr   | ₹4,000.00 Cr| ₹3,600.00 Cr | ₹500.00 Cr  | ₹3,000.00 Cr | 13.3333%     |
| Bank E      | ₹800.00 Cr   | ₹8,000.00 Cr| ₹7,200.00 Cr | ₹1,000.00 Cr| ₹6,000.00 Cr | 13.3333%     |
+─────────────+──────────────+─────────────+──────────────+─────────────+──────────────+──────────────+
```

### Bilateral Lending Claims Table:
1. **Bank B $\to$ Bank E**: Exposure = **₹300.00 Cr**, Recovery Rate = **0.20** ($\text{LGD} = 80\%$).
2. **Bank A $\to$ Bank B**: Exposure = **₹500.00 Cr**, Recovery Rate = **0.10** ($\text{LGD} = 90\%$).
3. **Bank C $\to$ Bank B**: Exposure = **₹150.00 Cr**, Recovery Rate = **0.00** ($\text{LGD} = 100\%$).
4. **Bank D $\to$ Bank A**: Exposure = **₹200.00 Cr**, Recovery Rate = **0.25** ($\text{LGD} = 75\%$).

---

## 2. Benchmark 1: 0% Liquidity Shock (Pure Credit Contagion)

```text
========================================================================================================================
                                     BENCHMARK 1 EXECUTION TRACE (0% SHOCK)
========================================================================================================================
```

### Round 0: Exogenous Shock
- **Bank E** suffers an exogenous default shock.
- Bank E status transitions: `ACTIVE` $\to$ `DEFAULTED` (Cause: `EXOGENOUS_SHOCK`).
- Bank E capital: $C_E = \text{₹800.00 Cr} \to \text{₹0.00 Cr}$.

### Round 1: Default of Bank E Propagates Upstream to Bank B
- Creditor of Bank E is **Bank B** holding claim $E_{BE} = \text{₹300.00 Cr}$ ($R = 0.20$).
- Credit loss absorbed by Bank B:
  $$\Delta C_B = E_{BE} \times (1 - R) = 300.00 \times (1 - 0.20) = \text{₹240.0000 Cr}$$
- Bank B updated capital: $C_B = 600.00 - 240.00 = \text{₹360.0000 Cr}$.
- Bank B post-shock CAR:
  $$\text{CAR}_B = \frac{360.00}{5000.00} = 7.2000\% < 8.0000\% \quad (\text{Regulatory Threshold } \tau_{\text{reg}})$$
- **Bank B transitions to `DEFAULTED`** (Cause: `COUNTERPARTY_LOSS`).

### Round 2: Default of Bank B Propagates to Bank A and Bank C
- **Creditor 1: Bank A** holds claim $E_{AB} = \text{₹500.00 Cr}$ ($R = 0.10$).
  $$\Delta C_A = 500.00 \times (1 - 0.10) = \text{₹450.0000 Cr}$$
  $$C_A = 1000.00 - 450.00 = \text{₹550.0000 Cr}$$
  $$\text{CAR}_A = \frac{550.00}{8000.00} = 6.8750\% < 8.0000\% \implies \textbf{Bank A transitions to DEFAULTED}.$$
- **Creditor 2: Bank C** holds claim $E_{CB} = \text{₹150.00 Cr}$ ($R = 0.00$).
  $$\Delta C_C = 150.00 \times (1 - 0.00) = \text{₹150.0000 Cr}$$
  $$C_C = 500.00 - 150.00 = \text{₹350.0000 Cr}$$
  $$\text{CAR}_C = \frac{350.00}{4000.00} = 8.7500\% \ge 8.0000\% \implies \textbf{Bank C remains solvent, transitions to DISTRESSED}.$$

### Round 3: Default of Bank A Propagates to Bank D
- Creditor of Bank A is **Bank D** holding claim $E_{DA} = \text{₹200.00 Cr}$ ($R = 0.25$).
- Credit loss absorbed by Bank D:
  $$\Delta C_D = 200.00 \times (1 - 0.25) = \text{₹150.0000 Cr}$$
  $$C_D = 400.00 - 150.00 = \text{₹250.0000 Cr}$$
  $$\text{CAR}_D = \frac{250.00}{3000.00} = 8.3333\% \ge 8.0000\% \implies \textbf{Bank D remains solvent, transitions to DISTRESSED}.$$

### Round 4: Termination
- No new defaults occur in Round 4. The cascade terminates.

### Benchmark 1 Final Reconciled Output:
- **Defaulted Institutions**: **3** (Bank E, Bank B, Bank A).
- **Distressed Institutions**: **2** (Bank C, Bank D).
- **Credit Loss**: $240 + 450 + 150 + 150 = \text{₹990.0000 Cr}$.
- **Liquidity / Haircut / MTM Losses**: **₹0.0000 Cr**.
- **Total Systemic Capital Loss**: **₹990.0000 Cr**.
- **Systemic DebtRank**:
  $$\text{DebtRank} = \frac{990.0000}{3300.0000} = \mathbf{0.3000 \quad (30.0000\%)}$$

---

## 3. Benchmark 2: 20% Liquidity Shock (Credit + Fire-Sale Contagion)

```text
========================================================================================================================
                                     BENCHMARK 2 EXECUTION TRACE (20% SHOCK)
========================================================================================================================
```

### Round 1:
1. **Credit Write-Down on Bank B**: Bank E default causes ₹240.00 Cr credit loss on Bank B ($C_B: 600 \to 360$, $\text{CAR}_B = 7.20\% \implies \text{DEFAULTED}$).
2. **Liquidity Outflow Demand on Defaulting Banks**:
   - Outflow ratio $\lambda = 0.20$.
   - **Bank B**: Outflow $D_B = 0.20 \times 5400 = \text{₹1,080.00 Cr}$. Cash $= \text{₹800.00 Cr}$.
     $$\text{Shortfall}_B = 1080 - 800 = \text{₹280.00 Cr}$$
     Liquidates **₹285.71 Cr** of Government Bonds ($h=2\%$). Realized Haircut Loss = **₹5.71 Cr**.
     Market price of Government Bonds drops **0.57%** ($1.0000 \to 0.9943$).
     MTM losses absorbed across holdings: Bank A: ₹24.23 Cr, Bank B: ₹6.92 Cr, Bank C: ₹12.55 Cr, Bank D: ₹10.00 Cr, Bank E: ₹20.00 Cr.
   - **Bank E**: Outflow $D_E = 0.20 \times 7200 = \text{₹1,440.00 Cr}$. Cash $= \text{₹1,000.00 Cr}$.
     $$\text{Shortfall}_E = 1440 - 1000 = \text{₹440.00 Cr}$$
     Liquidates **₹451.46 Cr** of Government Bonds ($h=2\%$). Realized Haircut Loss = **₹8.85 Cr**.
     Market price drops further by **0.90%** ($0.9943 \to 0.9853$).
     Additional MTM losses: Bank A: ₹38.07 Cr, Bank B: ₹10.86 Cr, Bank C: ₹19.72 Cr, Bank D: ₹15.69 Cr, Bank E: ₹13.18 Cr.

### Round 2:
1. **Credit Write-Downs from Default of Bank B**:
   - Bank A loses ₹450.00 Cr ($C_A: 937.70 \to 487.70$, $\text{CAR}_A = 6.10\% < 8.00\% \implies \text{DEFAULTED}$).
   - Bank C loses ₹150.00 Cr ($C_C: 467.73 \to 317.73$, $\text{CAR}_C = 7.94\% < 8.00\% \implies \text{DEFAULTED}$).
2. **Liquidity Outflow Demand on Newly Defaulted Banks**:
   - **Bank A**: Outflow $D_A = 0.20 \times 9000 = \text{₹1,800.00 Cr}$. Cash $= \text{₹1,500.00 Cr} \implies \text{Shortfall}_A = \text{₹300.00 Cr}$.
     Liquidates **₹310.66 Cr** of Government Bonds. Realized Haircut = **₹6.09 Cr**.
     Government bond price drops to **0.9790**. MTM losses push **Bank D capital to ₹348.62 Cr ($\text{CAR}_D = 11.62\%$)**.
   - **Bank C**: Outflow $D_C = 0.20 \times 4500 = \text{₹900.00 Cr}$. Cash $= \text{₹600.00 Cr} \implies \text{Shortfall}_C = \text{₹300.00 Cr}$.
     Liquidates **₹312.65 Cr** of Government Bonds. Realized Haircut = **₹5.97 Cr**.
     Government bond price drops to **0.9728**. MTM losses push **Bank D capital to ₹329.83 Cr ($\text{CAR}_D = 10.99\%$)**.

### Round 3:
1. **Credit Write-Down from Default of Bank A**:
   - Bank D loses ₹150.00 Cr on claim ($C_D: 329.83 \to 179.83$, $\text{CAR}_D = 5.99\% < 8.00\% \implies \text{DEFAULTED}$).
2. **Liquidity Outflow on Bank D**:
   - Outflow $D_D = 0.20 \times 3600 = \text{₹720.00 Cr}$. Cash $= \text{₹500.00 Cr} \implies \text{Shortfall}_D = \text{₹220.00 Cr}$.
   - Liquidates **₹230.82 Cr** of Government Bonds. Realized Haircut = **₹4.81 Cr**.
   - Government bond price drops to **0.9682**.

### Benchmark 2 Final Reconciled Output:
- **Defaulted Institutions**: **5** (All 5 Defaulted).
- **Distressed Institutions**: **0**.
- **Credit Loss**: **₹990.0000 Cr**.
- **Total Liquidity Shortfall**: $280 + 440 + 300 + 300 + 220 = \text{₹1,540.0000 Cr}$.
- **Gross Forced Asset Sales**: **₹1,591.2968 Cr**.
- **Realized Liquidation Haircut**: **₹31.4286 Cr**.
- **Mark-to-Market Loss**: **₹419.0412 Cr**.
- **Total Systemic Capital Loss**:
  $$\text{Total Loss} = 990.0000 + 31.4286 + 419.0412 = \mathbf{₹1,440.4697 \text{ Cr}}$$
- **Systemic DebtRank**:
  $$\text{DebtRank} = \frac{1440.4697}{3300.0000} = \mathbf{0.4365 \quad (43.6506\%)}$$

---

## 4. Benchmark 3: 40% Liquidity Shock (Severe Fire-Sale Collapse)

```text
========================================================================================================================
                                     BENCHMARK 3 EXECUTION TRACE (40% SHOCK)
========================================================================================================================
```

- **Deposit Outflow Ratio**: $\lambda = 0.40$ ($40\%$ deposit run on all defaulting banks).
- **Total Liquidity Shortfall**: **₹7,480.0000 Cr**.
- **Gross Asset Sales**: **₹8,136.6471 Cr** of Government Bonds sold across all banks.
- **Government Bond Price**: Drops from $1.0000 \to 0.8473$ ($-15.27\%$ market crash).
- **Realized Execution Haircut Loss**: **₹152.6531 Cr**.
- **Mark-to-Market Revaluation Loss**: **₹1,413.1437 Cr**.
- **Credit Loss**: **₹990.0000 Cr**.
- **Total Systemic Capital Loss**:
  $$\text{Total Loss} = 990.0000 + 152.6531 + 1413.1437 = \mathbf{₹2,555.7968 \text{ Cr}}$$
- **Systemic DebtRank**:
  $$\text{DebtRank} = \frac{2555.7968}{3300.0000} = \mathbf{0.7745 \quad (77.4484\%)}$$
