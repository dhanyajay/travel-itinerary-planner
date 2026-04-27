"""
tools/budget_tool.py

LangChain @tool for budget calculation and iterative validation.

The agent calls this LAST — after collecting flight, hotel, and activity costs.
If the total exceeds the budget, the tool returns specific reduction suggestions
so the agent can re-plan (iterative budget checking).
"""

import json
from langchain.tools import tool


@tool
def budget_tool(total_budget: float, items: list) -> str:
    """
    Calculate total trip cost, validate against budget, and suggest cuts if over.

    This tool supports iterative budget checking — if the plan exceeds budget,
    call it again after adjusting hotel tier or removing paid activities.

    Args:
        total_budget: User's total budget in INR (float)
        items: List of cost items. Each item must be a dict:
               {"label": str, "cost": float}
               Example:
               [
                 {"label": "Flight (roundtrip)", "cost": 8500},
                 {"label": "Hotel (3 nights @ ₹4500)", "cost": 13500},
                 {"label": "Activities", "cost": 2000},
                 {"label": "Food (3 days @ ₹800)", "cost": 2400},
                 {"label": "Local transport", "cost": 600}
               ]

    Returns:
        JSON with total, remaining, per-item breakdown, within_budget flag,
        and specific reduction suggestions if over budget.
    """
    if not isinstance(items, list) or len(items) == 0:
        return json.dumps({
            "error": "items must be a non-empty list of {label, cost} dicts."
        })

    total = 0.0
    breakdown = []

    for item in items:
        label = str(item.get("label", "Unknown"))
        try:
            cost = float(item.get("cost", 0))
        except (TypeError, ValueError):
            cost = 0.0
        total += cost
        pct = round(cost / total_budget * 100, 1) if total_budget > 0 else 0.0
        breakdown.append({
            "label":           label,
            "cost_inr":        round(cost),
            "pct_of_budget":   pct,
        })

    # Sort by cost descending for readability
    breakdown.sort(key=lambda x: x["cost_inr"], reverse=True)

    remaining      = round(total_budget - total)
    within_budget  = total <= total_budget
    overage        = round(total - total_budget) if not within_budget else 0

    # Build reduction suggestions when over budget
    suggestions = []
    if not within_budget:
        hotel_items = [b for b in breakdown if "hotel" in b["label"].lower()]
        if hotel_items:
            savings_needed = overage
            suggestions.append(
                f"Reduce hotel budget by ₹{savings_needed:,} — try a lower-rated property "
                f"or negotiate fewer nights."
            )
        activity_items = [
            b for b in breakdown
            if "activit" in b["label"].lower() and b["cost_inr"] > 0
        ]
        if activity_items:
            suggestions.append(
                "Replace paid activities with free ones (heritage walks, markets, parks)."
            )
        food_items = [b for b in breakdown if "food" in b["label"].lower()]
        if food_items and food_items[0]["cost_inr"] > 500:
            suggestions.append(
                "Reduce food budget — use local dhabas instead of restaurants (saves ₹300–500/day)."
            )

    return json.dumps({
        "within_budget":   within_budget,
        "total_cost_inr":  round(total),
        "budget_inr":      round(total_budget),
        "remaining_inr":   remaining,
        "overage_inr":     overage,
        "breakdown":       breakdown,
        "suggestions":     suggestions,
        "status_message": (
            f"✓ Under budget with ₹{remaining:,} to spare."
            if within_budget and remaining / total_budget > 0.1
            else f"✓ Just within budget (₹{remaining:,} remaining)."
            if within_budget
            else f"✗ Over budget by ₹{overage:,}. See suggestions."
        ),
    })
