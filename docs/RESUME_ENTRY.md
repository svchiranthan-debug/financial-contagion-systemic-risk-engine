# Resume & Portfolio Entry Guide

**Project**: Financial Contagion & Systemic Risk Engine (Systemic Risk Observatory)  
**Repository**: `https://github.com/systemic-risk/financial-contagion-engine`  
**Tech Stack**: Python 3.12, FastAPI, SQLAlchemy, NetworkX, React 18, TypeScript 5.7, Tailwind CSS, Recharts, @xyflow/react, Docker, Pytest, Vitest.

---

## 1. Single-Line Project Title
**Financial Contagion & Systemic Risk Engine** | *Python, FastAPI, NetworkX, React, TypeScript, Docker*

---

## 2. Two-Line Concise Summary
Architected a deterministic quantitative risk engine modeling dual-channel financial contagion (credit write-downs & fire-sale devaluation) with sub-millisecond simulation latency (< 0.25ms). Built an interactive React/TypeScript Systemic Risk Observatory dashboard with directed graph exploration and 144 automated tests.

---

## 3. Standard 3-Bullet Resume Version (Recommended)
- **Quantitative Contagion Engine**: Developed a high-performance Python/FastAPI risk engine simulating recursive credit default cascades and liquidity fire-sales across directed interbank networks, achieving **< 0.25ms execution latency** with 100% loss conservation.
- **Macroprudential Analytics & Invariant Verification**: Implemented graph centrality (PageRank, betweenness), DebtRank scoring, and 3D parameter sweeps; enforced **10 mathematical invariant test suites** and proven policy intervention tipping points ($-68.3\%$ loss reduction with +20% capital buffers).
- **Full-Stack Observatory Dashboard**: Built a responsive React 18 / TypeScript SPA featuring interactive directed network visualization (@xyflow/react), multi-scenario comparisons (Recharts), and forensic timelines backed by **144 unit/E2E tests** and multi-stage Docker deployment.

---

## 4. Technically Aggressive Version (For Quant / Senior Backend / Systems Roles)
- **Engineered Dual-Channel Contagion State Machine**: Formulated round-based deterministic default propagation with priority asset liquidations (`Govt` $\to$ `Corp` $\to$ `Equity`), linear market price elasticity, and mark-to-market revaluation, proving zero double counting between realized haircuts and portfolio devaluations.
- **Formal Verification & Test Invariance**: Designed 10 structural property invariants covering loss conservation ($\Delta C_{\text{sys}} = \Delta C_{\text{credit}} + \Delta C_{\text{realized}} + \Delta C_{\text{MTM}}$), recovery monotonicity, state isolation, and zero database mutations across 124 backend Pytest suites and 20 frontend Vitest journeys.
- **Modular Macroprudential Architecture**: Coupled a headless FastAPI REST engine with a React 18/TypeScript 5.7 observatory using custom ReactFlow DAG topologies, Pydantic v2 validation, Nginx reverse proxying, and Docker Compose orchestration.

---

## 5. Recruiter-Friendly Version (For Generalist Software Engineering Roles)
- **Financial Systemic Risk Observatory**: Built a full-stack financial risk visualization platform that helps analysts understand how bank failures trigger domino effects throughout the financial system.
- **Robust End-to-End Testing**: Implemented 144 automated tests across backend (Pytest) and frontend (Vitest) with 100% pass rate, ensuring high stability, sub-millisecond computation speed, and zero regression defects.
- **Production Packaging & CI/CD**: Containerized the multi-service application with Docker and Docker Compose, configured automated GitHub Actions CI pipelines, and authored comprehensive technical documentation and demo walkthroughs.
