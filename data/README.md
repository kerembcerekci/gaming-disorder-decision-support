# Data

| File | Source | How to get it |
|---|---|---|
| `raw/GamingStudy_data.csv` | Sauter, M., & Draschkow, D. (2017). *Are gamers sad and isolated? A database about the anxiety, life satisfaction and social phobia of over 13,000 participants.* PsyArXiv. https://doi.org/10.31234/osf.io/mfajz | Not included in this repository. Download *Online Gaming Anxiety Data* from Kaggle (`GamingStudy_data.csv`) and place it in `data/raw/`. |
| `raw/ILO_employment_by_age.csv` | ILOSTAT, *Employment by sex and age (thousands)*, annual, Labour Force Surveys (EMP_TEMP_SEX_AGE_NB_A). Filtered to sex = Total, 5- and 10-year age bands 15–34, years 2015–2025. | ilostat.ilo.org → Data explorer |
| `raw/WB_internet_users.csv` | World Bank, *Individuals using the Internet (% of population)*, IT.NET.USER.ZS | data.worldbank.org/indicator/IT.NET.USER.ZS → Download CSV |
| `raw/country_regions.csv` | Country → ISO3 → continent lookup built with the `country_converter` package (two manual fixes: Macau, Nauru). | Included |
| `processed/rq2_country_estimates.csv` | Output of `notebooks/03_rq2_monte_carlo.ipynb` | Included (used by the app) |
| `processed/young_workers_clean.csv` | Output of `notebooks/01_data_cleaning_eda.ipynb` | Not included (derived from the survey microdata) — recreate by running notebook 01 |
