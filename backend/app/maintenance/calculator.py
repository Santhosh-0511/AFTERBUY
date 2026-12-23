def compare_repair_vs_replacement(
    *,
    repair_cost_minor: int,
    expected_life_after_repair_years: float,
    replacement_cost_minor: int,
    expected_new_product_life_years: float,
    annual_operating_diff_minor: int = 0,
    resale_value_minor: int = 0,
) -> dict:
    """
    Deterministic annualized cost comparison for Repair vs. Replacement.
    Returns both annualized costs and a transparent comparison (never a guarantee).
    """
    repair_years = max(0.25, expected_life_after_repair_years)
    new_years = max(0.25, expected_new_product_life_years)

    repair_annual = round(repair_cost_minor / repair_years) + max(0, annual_operating_diff_minor)
    net_replacement = max(0, replacement_cost_minor - max(0, resale_value_minor))
    replacement_annual = round(net_replacement / new_years)

    diff = abs(repair_annual - replacement_annual)
    if repair_annual < replacement_annual * 0.9:
        summary = "Repair has a lower estimated annualized cost under your assumptions."
        leaning = "repair"
    elif replacement_annual < repair_annual * 0.9:
        summary = "Replacement has a lower estimated annualized cost under your assumptions."
        leaning = "replace"
    else:
        summary = "Estimated annualized costs are close; consider warranty status and reliability."
        leaning = "close"

    return {
        "repair_annual_cost_minor": repair_annual,
        "replacement_annual_cost_minor": replacement_annual,
        "annual_difference_minor": diff,
        "leaning": leaning,
        "summary": summary,
    }
