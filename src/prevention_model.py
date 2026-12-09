"""
Prevention budget allocation model (RQ3).

A linear program that decides how many young workers each prevention
intervention should reach so that the expected number of people helped
(cases prevented or reliably improved within one year) is maximised.
Solved with SciPy's HiGHS solver (scipy.optimize.linprog).

Decision variables
------------------
x1  Universal awareness programme         – all young workers
x2  Online screening                      – young workers who use the Internet
x3  Brief digital self-help (selective)   – screened people classified as at risk
x4  Digital therapy programme (indicated) – screened people with gaming disorder symptoms
x5  Individual CBT (indicated)            – screened people with gaming disorder symptoms
"""
from dataclasses import asdict, dataclass, replace

import numpy as np
from scipy.optimize import linprog

VARIABLES = {
    "x1": "Universal awareness programme",
    "x2": "Online screening",
    "x3": "Brief digital self-help (selective)",
    "x4": "Digital therapy programme (indicated)",
    "x5": "Individual CBT (indicated)",
}

CONSTRAINTS = {
    "budget": "Total cost ≤ budget",
    "reach_universal": "x1 ≤ young workers",
    "reach_screening": "x2 ≤ young workers using the Internet",
    "funnel_at_risk": "x3 ≤ uptake × at-risk share × x2",
    "funnel_cases": "x4 + x5 ≤ uptake × prevalence × x2",
    "digital_suitability": "x4 ≤ digital-suitable share × uptake × prevalence × x2",
    "therapist_capacity": "CBT hours per person × x5 ≤ therapist hours",
    "equity_cbt": "x5 ≥ minimum CBT coverage × (1 − digital-suitable share) × uptake × prevalence × x2",
}


@dataclass
class Params:
    # Population (default: Türkiye, from notebook 03)
    young_workers: float = 12_163_815          # employed aged 18–34 (ILO, 2025)
    internet_share: float = 0.90               # World Bank
    prevalence: float = 0.0496                 # gaming disorder, median of RQ2 simulation
    at_risk_share: float = 0.05                # sub-threshold at-risk share (assumption)

    # Budget and capacity
    budget: float = 5_000_000                  # EUR per year
    therapist_hours: float = 50_000            # hours per year available for CBT
    cbt_hours_per_person: float = 12           # 12 sessions

    # Costs per person (EUR)
    c1: float = 10      # awareness programme (assumption)
    c2: float = 3       # online screening (assumption)
    c3: float = 40      # brief digital self-help (assumption)
    c4: float = 350     # digital therapy programme (Niemann et al., 2023)
    c5: float = 1200    # individual CBT: 12 sessions × ~100 EUR (Gandjour, 2024)

    # Expected people helped per person reached (one-year horizon)
    e1: float = 0.00225  # 1.5% incidence × 15% relative risk reduction (assumption)
    e3: float = 0.06     # 20% progression × 30% relative risk reduction (assumption)
    e4: float = 0.381    # 65.4% − 27.3% reliable change (Niemann et al., 2023)
    e5: float = 0.428    # Kraemer success-rate difference for d = 0.8 (Harpas et al., 2025, adult-adjusted)

    # Participation
    uptake: float = 0.30            # share of identified people who accept an intervention (assumption)
    digital_suitable: float = 0.60  # share of cases suitable for / preferring digital therapy (assumption)

    # Equity (optional): minimum share of identified non-digital cases that must receive CBT
    min_cbt_coverage: float = 0.0

    def to_dict(self):
        return asdict(self)


def solve(p: Params) -> dict:
    """Solve the LP and return the allocation, people helped and shadow prices."""
    keys = list(VARIABLES)
    benefit = np.array([p.e1, 0.0, p.e3, p.e4, p.e5])
    cost = np.array([p.c1, p.c2, p.c3, p.c4, p.c5])
    cases_per_screen = p.uptake * p.prevalence

    # Every constraint written as  A @ x <= b   (order matches CONSTRAINTS)
    A = np.array([
        cost,                                                        # budget
        [1, 0, 0, 0, 0],                                             # reach_universal
        [0, 1, 0, 0, 0],                                             # reach_screening
        [0, -p.uptake * p.at_risk_share, 1, 0, 0],                   # funnel_at_risk
        [0, -cases_per_screen, 0, 1, 1],                             # funnel_cases
        [0, -p.digital_suitable * cases_per_screen, 0, 1, 0],        # digital_suitability
        [0, 0, 0, 0, p.cbt_hours_per_person],                        # therapist_capacity
        [0, p.min_cbt_coverage * (1 - p.digital_suitable) * cases_per_screen, 0, 0, -1],  # equity_cbt
    ], dtype=float)
    b = np.array([p.budget, p.young_workers, p.young_workers * p.internet_share,
                  0, 0, 0, p.therapist_hours, 0], dtype=float)

    res = linprog(-benefit, A_ub=A, b_ub=b, bounds=[(0, None)] * 5, method="highs")

    alloc = dict(zip(keys, res.x)) if res.success else dict.fromkeys(keys, 0.0)
    spend = {k: alloc[k] * c for k, c in zip(keys, cost)}
    helped = -res.fun if res.success else 0.0
    # linprog minimises −benefit, so the marginals are negated to read as
    # "extra people helped per extra unit of the right-hand side"
    shadow = dict(zip(CONSTRAINTS, -res.ineqlin.marginals)) if res.success else {}

    return {
        "status": res.message,
        "success": bool(res.success),
        "allocation": alloc,
        "spend": spend,
        "people_helped": helped,
        "total_spend": float(sum(spend.values())),
        "cost_per_person_helped": float(sum(spend.values()) / helped) if helped else float("nan"),
        "shadow_prices": shadow,
    }


__all__ = ["Params", "solve", "VARIABLES", "CONSTRAINTS", "replace"]
