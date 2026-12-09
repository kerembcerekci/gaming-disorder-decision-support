"""
Gaming Disorder Prevention Planner — Streamlit decision-support app.

Run locally from the project root:
    streamlit run app/app.py
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.prevention_model import CONSTRAINTS, VARIABLES, Params, solve  # noqa: E402

COUNTRY_FILE = ROOT / "data" / "processed" / "rq2_country_estimates.csv"
SLOPES_FILE = ROOT / "reports" / "tables" / "rq1_simple_slopes.csv"
COLORS = {"x1": "#adb5bd", "x2": "#89c2d9", "x3": "#90be6d", "x4": "#2a6f97", "x5": "#e76f51"}

st.set_page_config(page_title="Gaming Disorder Prevention Planner", page_icon="🎮", layout="wide")


@st.cache_data
def load_countries() -> pd.DataFrame:
    df = pd.read_csv(COUNTRY_FILE)
    df["prevalence_used"] = df["at_risk_A_median"] / (df["employed_18_34_median"] * df["internet_share"])
    return df.sort_values("country").reset_index(drop=True)


@st.cache_data
def load_slopes() -> pd.DataFrame:
    return pd.read_csv(SLOPES_FILE)


def fmt_int(x: float) -> str:
    return f"{x:,.0f}"


countries = load_countries()
default_idx = int(countries.index[countries["iso3"] == "TUR"][0])
base = Params()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Scenario")
    country_name = st.selectbox("Country", countries["country"], index=default_idx)
    c = countries[countries["country"] == country_name].iloc[0]
    st.caption(f"ILO employment data: {int(c['year'])} · Internet use: {c['internet_share']:.0%}")

    budget_m = st.number_input("Annual prevention budget (EUR million)", min_value=0.1, max_value=1000.0,
                               value=5.0, step=0.5)
    therapist_hours = st.number_input("Therapist hours available per year", min_value=0, max_value=5_000_000,
                                      value=50_000, step=5_000)
    min_cbt = st.slider("Equity: minimum CBT coverage for people not suited to digital care",
                        0, 100, 0, step=5, format="%d%%",
                        help="0% = pure efficiency. Higher values guarantee face-to-face care for more people, "
                             "at the cost of helping fewer people in total.") / 100

    with st.expander("Model assumptions"):
        st.caption("Defaults come from the literature where available (see *Method & sources*).")
        prevalence = st.slider("Gaming disorder prevalence among online young workers", 0.01, 0.10,
                               float(round(c["prevalence_used"], 4)), 0.001, format="%.3f")
        at_risk_share = st.slider("At-risk (sub-threshold) share", 0.01, 0.15, base.at_risk_share, 0.005, format="%.3f")
        uptake = st.slider("Uptake among identified people", 0.05, 0.80, base.uptake, 0.05)
        digital_suitable = st.slider("Share of cases suited to digital therapy", 0.1, 1.0, base.digital_suitable, 0.05)
        st.markdown("**Cost per person (EUR)**")
        c1 = st.number_input("x1 Awareness programme", value=float(base.c1), min_value=0.0)
        c2 = st.number_input("x2 Online screening", value=float(base.c2), min_value=0.0)
        c3 = st.number_input("x3 Brief digital self-help", value=float(base.c3), min_value=0.0)
        c4 = st.number_input("x4 Digital therapy programme", value=float(base.c4), min_value=0.0)
        c5 = st.number_input("x5 Individual CBT", value=float(base.c5), min_value=0.0)
        st.markdown("**People helped per person reached**")
        e1 = st.number_input("x1 Awareness", value=base.e1, min_value=0.0, max_value=1.0, format="%.5f")
        e3 = st.number_input("x3 Brief self-help", value=base.e3, min_value=0.0, max_value=1.0, format="%.3f")
        e4 = st.number_input("x4 Digital therapy", value=base.e4, min_value=0.0, max_value=1.0, format="%.3f")
        e5 = st.number_input("x5 Individual CBT", value=base.e5, min_value=0.0, max_value=1.0, format="%.3f")

params = replace(
    base,
    young_workers=float(c["employed_18_34_median"]), internet_share=float(c["internet_share"]),
    prevalence=prevalence, at_risk_share=at_risk_share, budget=budget_m * 1e6,
    therapist_hours=float(therapist_hours), uptake=uptake, digital_suitable=digital_suitable,
    min_cbt_coverage=min_cbt, c1=c1, c2=c2, c3=c3, c4=c4, c5=c5, e1=e1, e3=e3, e4=e4, e5=e5,
)
result = solve(params)

# ------------------------------------------------------------------ header
st.title("🎮 Gaming Disorder Prevention Planner")
st.markdown(
    "Decision support for allocating a **prevention budget for problematic gaming among young working adults "
    "(18–34)**. The tool combines survey data, global labour statistics and a linear programming model."
)

tab_problem, tab_plan, tab_budget, tab_method = st.tabs(
    ["1 · The problem", "2 · Optimal plan", "3 · What if the budget changes?", "4 · Method & sources"]
)

# ------------------------------------------------------------------ tab 1
with tab_problem:
    st.subheader(f"How many young workers are at risk in {country_name}?")
    k1, k2, k3 = st.columns(3)
    k1.metric("Employed aged 18–34", fmt_int(c["employed_18_34_median"]))
    k2.metric("Use the Internet", f"{c['internet_share']:.0%}")
    k3.metric("Estimated at risk of gaming disorder", fmt_int(c["at_risk_A_median"]),
              help="Median of 10,000 Monte Carlo simulations")
    st.caption(f"90% uncertainty interval: {fmt_int(c['at_risk_A_p5'])} – {fmt_int(c['at_risk_A_p95'])} people. "
               f"Worldwide (176 countries): about 31 million young workers (24–40 million).")

    top = countries.nlargest(15, "at_risk_A_median").sort_values("at_risk_A_median")
    if country_name not in top["country"].values:
        top = pd.concat([countries[countries["country"] == country_name], top])
    fig = go.Figure(go.Bar(
        x=top["at_risk_A_median"] / 1e6, y=top["country"], orientation="h",
        marker_color=["#e76f51" if n == country_name else "#2a6f97" for n in top["country"]],
        error_x=dict(type="data", symmetric=False, color="#8d99ae", thickness=2, width=5,
                     array=(top["at_risk_A_p95"] - top["at_risk_A_median"]) / 1e6,
                     arrayminus=(top["at_risk_A_median"] - top["at_risk_A_p5"]) / 1e6)))
    fig.update_layout(title="Young workers at risk — largest countries (median, 90% interval)",
                      xaxis_title="Millions of people", height=460, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Who is most at risk? Findings from 2,486 young employed gamers")
    slopes = load_slopes()
    anx = slopes[slopes["Outcome"] == "Anxiety (GAD-7)"]
    fig2 = go.Figure(go.Scatter(
        x=anx["Slope per 10 h"], y=anx["Motivation"] + " (n=" + anx["n"].astype(str) + ")", mode="markers",
        marker=dict(size=12, color=["#4c72b0", "#dd8452", "#55a868", "#c44e52"]),
        error_x=dict(type="data", symmetric=False, color="#8d99ae", thickness=2, width=5,
                     array=anx["CI high"] - anx["Slope per 10 h"],
                     arrayminus=anx["Slope per 10 h"] - anx["CI low"])))
    fig2.add_vline(x=0, line_color="grey")
    fig2.update_layout(title="Change in anxiety (GAD-7) for +10 gaming hours per week, by motivation",
                       xaxis_title="Change in GAD-7 score (95% CI)", height=320, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig2, width="stretch")
    st.markdown(
        "- More gaming time goes with **higher anxiety** and **lower life satisfaction**, but the effects are small.\n"
        "- Players who play **to win** are the only group where anxiety clearly rises with gaming time.\n"
        "- Players who play **to relax** report the highest anxiety overall, regardless of hours.\n"
        "- *Cross-sectional data: associations, not causes.*"
    )

# ------------------------------------------------------------------ tab 2
with tab_plan:
    st.subheader(f"Optimal use of EUR {budget_m:,.1f} million per year in {country_name}")
    if not result["success"]:
        st.error(f"The model could not find a solution: {result['status']}")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("People helped per year", fmt_int(result["people_helped"]))
        m2.metric("Cost per person helped", f"EUR {result['cost_per_person_helped']:,.0f}")
        m3.metric("Budget used", f"{result['total_spend'] / params.budget:.0%}")

        plan = pd.DataFrame({
            "Variable": list(VARIABLES),
            "Intervention": list(VARIABLES.values()),
            "People reached": [result["allocation"][k] for k in VARIABLES],
            "Spend (EUR)": [result["spend"][k] for k in VARIABLES],
        })
        plan["Share of budget"] = plan["Spend (EUR)"] / params.budget
        st.dataframe(plan.style.format({"People reached": "{:,.0f}", "Spend (EUR)": "{:,.0f}",
                                        "Share of budget": "{:.1%}"}),
                     hide_index=True, width="stretch")
        fig3 = px.bar(plan, x="Spend (EUR)", y="Intervention", orientation="h", color="Variable",
                      color_discrete_map=COLORS)
        fig3.update_layout(showlegend=False, height=260, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="")
        st.plotly_chart(fig3, width="stretch")

        sp = result["shadow_prices"]
        st.markdown("#### Why this plan?")
        notes = [f"Every extra **EUR 1,000** of budget would help about **{1000 * sp['budget']:.2f} more people**."]
        if sp["therapist_capacity"] > 1e-9:
            notes.append(f"Therapist time is a bottleneck: one extra hour would help **{sp['therapist_capacity']:.3f}** more people.")
        else:
            notes.append("Therapist capacity is **not** a bottleneck at this budget.")
        if result["allocation"]["x2"] >= params.young_workers * params.internet_share * 0.999:
            notes.append("Everyone online is already screened — extra money goes to treatment and awareness.")
        if result["allocation"]["x5"] < 1 and min_cbt == 0:
            notes.append("Individual CBT is not used: screening plus digital therapy helps more people per euro. "
                         "Use the **equity** slider to guarantee face-to-face care.")
        for n in notes:
            st.markdown(f"- {n}")
        with st.expander("Shadow prices of all constraints"):
            st.dataframe(pd.DataFrame({"Constraint": list(sp), "Meaning": [CONSTRAINTS[k] for k in sp],
                                       "Shadow price": list(sp.values())}),
                         hide_index=True, width="stretch")

# ------------------------------------------------------------------ tab 3
with tab_budget:
    st.subheader("How many more people can each budget level help?")
    budgets = np.unique(np.concatenate([np.linspace(0.1, 3, 30), np.linspace(3, 20, 30)]) * params.budget)
    rows = []
    for B in budgets:
        r = solve(replace(params, budget=B))
        row = {"Budget (EUR m)": B / 1e6, "People helped": r["people_helped"]}
        row.update({VARIABLES[k]: r["spend"][k] / 1e6 for k in VARIABLES})
        rows.append(row)
    frontier = pd.DataFrame(rows)

    fig4 = px.line(frontier, x="Budget (EUR m)", y="People helped", markers=True)
    fig4.add_scatter(x=[budget_m], y=[result["people_helped"]], mode="markers",
                     marker=dict(size=14, color="#e76f51"), name="Your budget")
    fig4.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig4, width="stretch")

    mix = frontier.melt(id_vars="Budget (EUR m)", value_vars=list(VARIABLES.values()),
                        var_name="Intervention", value_name="Spend (EUR m)")
    fig5 = px.area(mix, x="Budget (EUR m)", y="Spend (EUR m)", color="Intervention",
                   color_discrete_sequence=list(COLORS.values()))
    fig5.update_layout(height=400, margin=dict(l=10, r=10, t=50, b=10), title="Optimal spending mix")
    st.plotly_chart(fig5, width="stretch")
    st.caption("The curve bends when the cheapest options run out (diminishing returns).")

# ------------------------------------------------------------------ tab 4
with tab_method:
    st.subheader("Model")
    st.markdown(
        "**Decision variables** (people reached per year): "
        "x1 universal awareness · x2 online screening · x3 brief digital self-help (selective) · "
        "x4 digital therapy (indicated) · x5 individual CBT (indicated).\n\n"
        "**Objective:** maximise expected people helped in one year, Z = e1·x1 + e3·x3 + e4·x4 + e5·x5.\n\n"
        "**Constraints:** budget · reach limits · screening funnel (people must be found before they can be "
        "treated) · digital suitability · therapist capacity · optional equity rule. "
        "Solved as a linear program with the HiGHS solver (SciPy)."
    )
    st.subheader("Data and key sources")
    st.markdown(
        "- Survey of 13,464 gamers: Sauter & Draschkow (2017), *PsyArXiv*, doi:10.31234/osf.io/mfajz\n"
        "- Employment by age: ILOSTAT, Labour Force Surveys (latest year 2018+)\n"
        "- Internet use: World Bank, indicator IT.NET.USER.ZS\n"
        "- Prevalence: Gisbert-Pérez et al. (2026), *Addictive Behaviors*; Stevens et al. (2021), *ANZJP*\n"
        "- Prevention levels: King et al. (2018), *Prevention Science*\n"
        "- Digital therapy cost and effect: Niemann et al. (2023), *IJERPH* (OMPRIS)\n"
        "- CBT effect: Harpas et al. (2025), *Psychiatry Research*\n"
        "- Budget allocation approach: Yaylali et al. (2018), *PLOS ONE*"
    )
    st.subheader("Limitations")
    st.markdown(
        "- Survey sample is mostly male online PC gamers recruited via Reddit.\n"
        "- Prevalence is not country-specific; costs are European reference values.\n"
        "- Awareness, screening and self-help parameters are assumptions — change them in the sidebar.\n"
        "- Linear model, one-year horizon, no relapse."
    )
