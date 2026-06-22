# AI-Driven Dropout Prediction and Survival Analysis in Education in Emergencies

**A Case Study of the AHEEN-RDP Pathways Program**

[![Conference](https://img.shields.io/badge/Conference-AWMLOA%202026-brown)](https://awmloa.org)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Data](https://img.shields.io/badge/Data-Not%20Shared%20(Privacy)-red)](#data-and-privacy)

> *"Education is a light that is portable — something that cannot be confiscated at the border or lost in displacement."*
> — Abroon, Dadaab refugee camp

---

## Overview

This repository contains the code, analysis notebooks, and paper accompanying the research presented at the **African Workshop on Machine Learning and Optimisation for Africa (AWMLOA-2026)**, 8–12 June 2026.

The paper demonstrates that **survival analysis is viable in data-constrained humanitarian education settings** — extending methods validated in mainstream university contexts to the fragmented, imprecise, staff-reported data conditions actually encountered in refugee education programmes.

**Authors:**
- Immaculate Wanjiru Kimani — AHEEN, University of Nairobi
- Prof. Barbara Moser-Mercer — AHEEN, University of Nairobi

**Contact:** immaculate.kimani@aheen.uonbi.ac.ke

---

## The Problem

Only **6% of refugee youth globally** access higher education. Traditional Monitoring, Evaluation, and Learning (MEL) systems in refugee education detect dropout only *after* it has occurred — by the next quarterly status update, weeks or months after disengagement began. The intervention window has already closed.

This work builds a system that estimates, for each currently enrolled student, the **probability of dropout within the next 90 days**, and surfaces that estimate to the case workers who can act on it — *before* the student is lost.

---

## Programme Context

The **AHEEN-RDP Pathways Program**, administered by the African Higher Education in Emergencies Network at the University of Nairobi (Mastercard Foundation-funded, 2024–2032), serves 800+ refugee and displaced learners across:

- Kenya (Kakuma refugee settlement, Dadaab)
- Somalia, South Sudan, Burundi, South Africa

Two analytical streams:
- **A&E Secondary** — Athletics & Education participants (Senior, U20, Kids Athletics, BB5)
- **HE Tertiary** — 546 students across 5 partner universities

---

## Key Findings

| Finding | Value |
|---------|-------|
| A&E Cox PH C-index | **0.960** |
| Absence rate hazard ratio | **23.83** (p < 0.005) |
| Age hazard ratio | **0.90 per year** (p < 0.005) |
| A&E confirmed exits modelled | **144 events / 324 rows** |
| September 2025 dropout concentration | **57.9% of all exits** |
| Year 1 A&E students retained above counterfactual | **~90** |
| Year 1 HE students retained above counterfactual | **~215** |

The dominant finding: **a student absent across all recorded monitoring periods faces a dropout hazard nearly 24 times higher than one with perfect attendance**. This is both statistically powerful and operationally legible — it tells a case worker exactly what to watch.

---

## Repository Structure

```
AWMLOA-2026/
│
├── AHEEN_Survival_Analysis_v3_1.ipynb   # Main survival analysis pipeline
├── AHEEN_MEAL_Analytics_v2.ipynb        # MEAL analytics and KPIs
├── final_openai_meal_report.ipynb       # AI-powered report generation
│
├── meal_module.py                       # Core MEAL functions and utilities
├── meal_report.py                       # Report generation logic
├── generate_pdf.py                      # PDF export for secretariat reports
├── run_meal_report.py                   # Entry point — runs the full pipeline
│
├── AI_ML_Survival_Analysis_in_EiE.pdf  # Conference paper (AWMLOA 2026)
│
├── .gitignore                           # Excludes all individual-level data
└── README.md                            # This file
```

---

## Notebooks in Detail

### `AHEEN_Survival_Analysis_v3_1.ipynb` — Main Analysis

This is the primary notebook. It implements the full four-layer pipeline:

**Layer 1 — Kaplan–Meier Survival Curves**
Non-parametric survival functions stratified by gender, curriculum system (CBC vs 8-4-4), and school. Valid with any number of events. These are the primary visual output for programme reporting.

**Layer 2 — Rule-Based Risk Scorer**
A transparent, interpretable fallback scorer that operates on two signals:
```
risk_score = min(40, absence_rate × 100) + trend_component + unknown_component
```
- Absence component (0–40 pts): proportion of periods where status ≠ "Ongoing"
- Trend component (0–40 pts): direction of status change across checkpoints
- Unknown component (0 or 20 pts): data blackout treated as moderate risk (Do No Harm)

Risk tiers: **OK** (0–30) · **FLAG** (31–60) · **URGENT** (61–100)

**Layer 3 — Cox Proportional Hazards Model**
Activates when confirmed event count reaches 30+ (10-events-per-feature rule). L2-penalised, with automatic fallback hierarchy: Cox PH → Weibull AFT → Logistic Regression.

Feature set (ordered by priority):
1. `absence_rate` — proportion of known periods where status ≠ "Ongoing"
2. `grade_num` — grade level (extracted from grade label)
3. `age` — computed as current year minus year of birth
4. `ed_trajectory` — slope of education scores across four observation points
5. `gender_F` — 1 if female
6. `system_CBC` — 1 if Competency-Based Curriculum (vs 8-4-4)

**Layer 4 — AI Intervention Recommendations**
For each URGENT active student, the Anthropic Claude API generates a structured 3–4 sentence recommendation covering most likely risk reason, immediate action, and 30-day monitoring signal. All recommendations are advisory — case worker decision is required.

---

### `AHEEN_MEAL_Analytics_v2.ipynb` — MEAL Analytics

Supporting analytics notebook covering:
- Cross-pillar KPI tracking (A&E, HE, Math Olympiad)
- Cohort-level retention and progression summaries
- Athletics–academics correlation analysis (English proficiency shift, 2024→2025)
- Higher Education stream survival curves by university and delivery mode

---

### `final_openai_meal_report.ipynb` — Report Generation

Generates the quarterly MEAL report for programme secretariat. Connects to the live PostgreSQL database, pulls current cohort data, runs the scoring pipeline, and formats outputs into downloadable PDF and Excel reports with individual risk flags — accessible only to authenticated secretariat users.

---

## Python Scripts

### `meal_module.py`
Core functions used across all notebooks and scripts:
- `load_ae_full()` — builds the stacked A&E survival dataset (active + confirmed exits)
- `fit_cox_robust()` — Cox PH with automatic fallback, 10-events-per-feature enforcement, L2 penalisation
- `score_students()` — applies fitted model to produce 90-day dropout probabilities
- `update_current_grade()` — grade progression model accounting for grade-age misalignment
- `absence_proxy_db()` / `absence_proxy_csv()` — computes absence_rate from status columns

### `meal_report.py`
Report formatting layer — takes scored output and structures it into programme-readable tables, tiered alert lists, and impact projection figures.

### `generate_pdf.py`
PDF export using WeasyPrint/ReportLab. Generates the secretariat-authenticated downloadable report with individual risk flags.

### `run_meal_report.py`
Single entry point to run the full pipeline end-to-end:
```bash
python run_meal_report.py
```
Requires a `.env` file with database credentials (see Setup below).

---

## Methodology Summary

### Why Survival Analysis, Not Classification?

Standard classifiers (logistic regression, random forests) require a binary label for every student: dropped out (1) or retained (0). But the majority of currently enrolled students are **censored** — we know they haven't dropped out *yet*, but we don't know their eventual outcome. Labelling them as "retained" artificially inflates the majority class and produces a model that systematically underestimates dropout risk.

Survival analysis models **time-to-event data with censoring as a first-class feature**. The Cox Proportional Hazards model specifies:

```
h(t | X) = h₀(t) · exp(β₁X₁ + ... + βₚXₚ)
```

Where `h₀(t)` is the baseline hazard and `β` is estimated by maximising the partial likelihood over confirmed dropout events only. Censored observations contribute information about *surviving up to a point* without being mislabelled.

This follows Ameri et al. (2016), who demonstrated Cox PH outperforms the best standard classifier by ~9 percentage points on a 7-year university dataset. Our contribution: adapting the same framework to **year-level start dates, quarterly status flags as event-time proxies, and staff-reported dropout lists** — the actual data conditions in a humanitarian education programme.

### The Grade Progression Model

A novel feature not present in comparable studies: `update_current_grade()` computes expected current grade as:

```
g_expected = g_start + (reference_year − start_year)
```

This addresses **grade-age misalignment** endemic to displaced learner populations — many Kakuma students experienced interrupted schooling, so the grade at enrolment understates their age, and the recorded grade may not reflect time elapsed. Without this correction, `grade_num` would be a misleading covariate.

### Event Definition

```
δᵢ = 1  if student ∈ confirmed dropouts
δᵢ = 0  if student ∈ returnees (returnee flag = 1, not a programme failure)
δᵢ = 0  if status_apr26 or status_jan26 = 'Ongoing'
δᵢ = 0  otherwise (conservative censoring)
```

Returnees — students who returned to their home countries — are recoded as censored, not events. Resettlement is a programme success.

---

## Setup

### Requirements

```bash
pip install -r requirements.txt
```

Core dependencies:
```
lifelines          # Survival analysis (KM, Cox PH, Weibull AFT)
pandas
numpy
anthropic          # AI intervention recommendations
fastapi            # Portal backend
sqlalchemy         # Database ORM
psycopg2           # PostgreSQL connector
matplotlib
seaborn
reportlab          # PDF generation
python-dotenv
```

### Environment Variables

Create a `.env` file in the project root (never commit this):

```
DB_HOST=your_host
DB_PORT=5432
DB_NAME=your_db
DB_USER=your_user
DB_PASSWORD=your_password
ANTHROPIC_API_KEY=your_key
```

### Running the Analysis

```bash
# Full pipeline
python run_meal_report.py

# Or open notebooks directly
jupyter notebook AHEEN_Survival_Analysis_v3_1.ipynb
```

---

## Data and Privacy

**Individual-level data is not shared in this repository.**

The programme serves refugee and displaced learners — a vulnerable population under ICRC data protection principles and the Do No Harm framework. Individual participant records (names, refugee IDs, school, demographic data, risk scores) are accessible only to authorised AHEEN secretariat staff through the authenticated portal.

What *is* available in this repository:
- All code used to produce the analysis
- The paper describing methods and aggregate findings
- Aggregate outputs (coefficient tables, KM curve data, risk score distributions) embedded in the paper and notebooks

Researchers wishing to replicate this work in their own programme context should use their own participant data with appropriate ethical clearance and data protection protocols.

---

## Ethical Framework

This system is designed around three principles:

**1. Human-in-the-loop.** The algorithm flags; the case worker acts. AI recommendations are advisory at every stage. No automated intervention is triggered without a human decision.

**2. Tiered access.** The public portal shows only aggregated KPIs. Individual risk flags are accessible only to authenticated secretariat staff via email OTP. No individual PII is exposed externally.

**3. Honest data maturity.** The pipeline communicates its own limitations — event counts, fallback model type, data gap flags. When data is insufficient for Cox PH, the system defaults to rule-based scoring rather than presenting spurious precision.

Planned Phase 3: SHAP-based fairness audits with disparate impact ratio P(flag|A)/P(flag|B) ≥ 0.80 threshold for gender and nationality features.

---

## Citation

If you use this code or methodology in your own work, please cite:

```bibtex
@inproceedings{kimani2026survival,
  title     = {AI-Driven Dropout Prediction and Survival Analysis in Education in Emergencies:
               A Case Study of the AHEEN-RDP Pathways Program},
  author    = {Kimani, Immaculate Wanjiru and Moser-Mercer, Barbara},
  booktitle = {Proceedings of the African Workshop on Machine Learning and
               Optimisation for Africa (AWMLOA-2026)},
  year      = {2026},
  month     = {June},
  address   = {Africa}
}
```

---

## Related Work

- Kimani, I.W. and Moser-Mercer, B. (2025). *Leveraging AI for MEL in Education in Emergencies.* ARUA Conference on AI in Education in Emergencies.
- Ameri, S. et al. (2016). *Survival analysis based framework for early prediction of student dropouts.* CIKM 2016.
- Mendenhall, M. et al. (2015). *Quality education for refugees in Kenya.* Journal on Education in Emergencies, 1(1).
- Mappillairaju, B. (2024). *Early student dropout detection in Indian secondary education: a survival analysis approach.* Journal of Computational Social Science.

---

## Funding

AHEEN RDP Pathways Programme · Mastercard Foundation · University of Nairobi
Project ID: G-202401-04366 (2024–2032)

---

*This work demonstrates that survival analysis is deployable in Education in Emergencies contexts despite data constraints that would cause most academic implementations to fail. The question is not whether AI-driven early warning is possible in Kakuma — this paper demonstrates that it is — but how quickly the underlying data infrastructure can be strengthened to realise the system's full analytical potential.*
