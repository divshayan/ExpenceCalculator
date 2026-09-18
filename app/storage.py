"""Simple JSON-backed storage for app settings (income data, fixed costs, etc.)."""
import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
INCOME_FILE = os.path.join(DATA_DIR, "income.json")


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def save_income(person1_name, person1_income, person2_name, person2_income, fixed_costs=None):
    """
    fixed_costs: list of dicts like {"description": str, "amount": float, "person": "person1"|"person2"}
    These are recurring costs each person already covers on their own (rent, subscriptions, etc.)
    outside of the shared credit-card invoice. They get netted against each person's share
    of the invoice when the final settlement is calculated.
    """
    ensure_data_dir()
    fixed_costs = fixed_costs or []

    total = person1_income + person2_income
    pct1 = (person1_income / total * 100) if total > 0 else 0
    pct2 = (person2_income / total * 100) if total > 0 else 0

    fixed_total1 = sum(fc["amount"] for fc in fixed_costs if fc["person"] == "person1")
    fixed_total2 = sum(fc["amount"] for fc in fixed_costs if fc["person"] == "person2")

    payload = {
        "person1": {
            "name": person1_name,
            "income": person1_income,
            "percentage": pct1,
            "fixed_costs_total": fixed_total1,
        },
        "person2": {
            "name": person2_name,
            "income": person2_income,
            "percentage": pct2,
            "fixed_costs_total": fixed_total2,
        },
        "fixed_costs": fixed_costs,
    }
    with open(INCOME_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def load_income():
    if not os.path.exists(INCOME_FILE):
        return None
    with open(INCOME_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
