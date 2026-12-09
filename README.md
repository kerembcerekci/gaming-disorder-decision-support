# Problematic Gaming Among Young Working Adults

**A data-driven risk analysis and decision-support framework for allocating gaming disorder prevention resources**

Capstone project · Industrial Engineering · Kerem Berkalp Çerekçi

🔗 **Live demo:** _link will be added after deployment_

---

## Why this project?
Gaming disorder has been an official diagnosis in the WHO's ICD-11 since 2019, and the definition explicitly mentions *occupational* impairment. Yet most research and almost all prevention programmes focus on children, adolescents and students. **Young working adults are an overlooked risk group**, and organisations that want to help them have no systematic way to decide where a limited prevention budget should go.

This project looks at the problem the way an industrial engineer would: measure it with real data, quantify the uncertainty, and then optimise the use of scarce resources.

## Research questions and answers

| # | Question | Method | Main finding |
|---|---|---|---|
| RQ1 | How is weekly gaming time related to anxiety and life satisfaction among young workers, and does this depend on *why* they play? | OLS regression with interaction terms (n = 2,486 employed gamers aged 18–34) | More gaming goes with slightly higher anxiety and lower life satisfaction. Motivation matters more than hours: the link between hours and anxiety is clear only for players who play **to win** (+0.69 GAD-7 points per extra 10 h/week). |
| RQ2 | How many young workers are at risk worldwide, and how uncertain is that number? | ILO employment data × meta-analytic prevalence × Internet use, 10,000 Monte Carlo simulations, 176 countries | About **31 million** young workers at risk (90% interval 24–40 million); about **542,000** in Türkiye. The biggest source of uncertainty is how prevalence studies are conducted. |
| RQ3 | How should a limited prevention budget be allocated? | Linear programming (universal → selective → indicated prevention funnel), sensitivity and robustness analysis | With EUR 5 million a year in Türkiye, **screening + digital therapy** helps about **3,200 people** a year (EUR 1,563 per person). This strategy stays optimal in 95% of 1,000 uncertain scenarios. Guaranteeing face-to-face CBT for everyone not suited to digital care costs about 23% of the total impact — a policy trade-off the tool makes visible. |

## Repository structure
```
├── app/                 Streamlit decision-support app
├── data/                Raw and processed data (see data/README.md)
├── docs/                Literature review matrix (17 peer-reviewed sources)
├── notebooks/           01 cleaning & EDA · 02 RQ1 regression · 03 RQ2 Monte Carlo · 04 RQ3 optimisation
├── reports/             Figures and result tables
└── src/                 Optimisation model shared by the notebooks and the app
```

## How to run it
```bash
conda create -n gaming-capstone python=3.12 -y
conda activate gaming-capstone
pip install -r requirements.txt                                   # app
pip install statsmodels matplotlib seaborn openpyxl jupyter       # notebooks

# Notebooks: run 01 → 04 in order (notebook 01 needs the survey file, see data/README.md)
# App:
streamlit run app/app.py
```

## Data sources
- Sauter & Draschkow (2017) gamer survey (13,464 respondents) — PsyArXiv, doi:10.31234/osf.io/mfajz
- ILOSTAT — Employment by sex and age, Labour Force Surveys
- World Bank — Individuals using the Internet (IT.NET.USER.ZS)
- Model parameters from peer-reviewed studies: Stevens et al. (2021), Gisbert-Pérez et al. (2026), King et al. (2018), Niemann et al. (2023), Harpas et al. (2025), Yaylali et al. (2018). Full list in `docs/Literature_Review_Matrix.xlsx`.

## Limitations
The survey sample is mostly male, online PC gamers recruited via Reddit; the data are cross-sectional and self-reported; prevalence is not country-specific; several prevention parameters are assumptions, which is why every result is accompanied by sensitivity analysis. See the notebooks for details.
