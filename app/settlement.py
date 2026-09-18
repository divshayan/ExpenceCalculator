"""Computes the two final numbers for a reviewed invoice. These are kept SEPARATE,
not merged into one blended figure:

1. Credit-card shares: each person's total fair share of the invoice, taken directly
   from the row-by-row arrow decisions (100/0, 50/50, or income-weighted per row).
   No further re-weighting is applied on top of that.
2. Fixed-cost balance: nets each person's already-paid fixed costs (from the income
   screen) against their income-weighted fair share of the combined fixed costs.
"""


def compute_settlement(processed_rows, income_data):
    name1 = income_data["person1"]["name"]
    name2 = income_data["person2"]["name"]
    pct1 = income_data["person1"]["percentage"] / 100
    fixed1 = income_data["person1"]["fixed_costs_total"]
    fixed2 = income_data["person2"]["fixed_costs_total"]

    # 1. Credit-card portion: straight sums of the arrow-key decisions, nothing else.
    owed1 = sum(r["share1"] for r in processed_rows)
    owed2 = sum(r["share2"] for r in processed_rows)

    # 2. Fixed-cost portion: netted against the income-weighted fair share.
    total_fixed = fixed1 + fixed2
    fair_fixed1 = pct1 * total_fixed
    fixed_balance_1 = fixed1 - fair_fixed1  # positive => name1 already overpaid on fixed costs

    if fixed_balance_1 > 0.005:
        fixed_summary = f"{name2} owes {name1} {fixed_balance_1:.2f} for fixed costs"
    elif fixed_balance_1 < -0.005:
        fixed_summary = f"{name1} owes {name2} {abs(fixed_balance_1):.2f} for fixed costs"
    else:
        fixed_summary = "Fixed costs are already even"

    return {
        "name1": name1,
        "name2": name2,
        "owed1": owed1,
        "owed2": owed2,
        "fixed_balance_1": fixed_balance_1,
        "fixed_summary": fixed_summary,
    }
