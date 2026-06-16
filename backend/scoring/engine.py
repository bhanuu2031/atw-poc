"""
Dealer Health Scoring Engine — Phase 0 POC

Computes a weighted composite score (0–100) across 5 dimensions:
  - Growth & Volume      30%
  - Payment Health       25%
  - Engagement           20%
  - Product Mix          15%
  - Risk Flags           10%

Outputs a full score breakdown with per-dimension explanations and tier.
"""

from datetime import date
from typing import Any


# ---------------------------------------------------------------------------
# Tier thresholds
# ---------------------------------------------------------------------------
TIERS = [
    (80, "Platinum"),
    (65, "Gold"),
    (50, "Silver"),
    (35, "Bronze"),
    (0,  "At-Risk"),
]

WEIGHTS = {
    "growth_volume":    0.30,
    "payment_health":   0.25,
    "engagement":       0.20,
    "product_mix":      0.15,
    "risk_flags":       0.10,
}


def _tier(score: float) -> str:
    for threshold, name in TIERS:
        if score >= threshold:
            return name
    return "At-Risk"


# ---------------------------------------------------------------------------
# Dimension scorers
# ---------------------------------------------------------------------------

def _score_growth_volume(dealer: dict) -> tuple[float, str]:
    """Growth & Volume (30%) — YoY unit growth + order frequency bonus."""
    orders = dealer.get("orders_current_year", [])
    units_current = sum(o[1] for o in orders)
    units_prior = dealer.get("units_prior_year", 0)
    order_count = len(orders)

    if units_prior == 0:
        yoy_pct = 0.0
    else:
        yoy_pct = (units_current - units_prior) / units_prior * 100

    # Base score from YoY growth
    if yoy_pct > 10:
        base = 85 + min(15, (yoy_pct - 10) * 0.5)
    elif yoy_pct >= -10:
        base = 60 + (yoy_pct + 10) * 1.0      # 60-80
    elif yoy_pct >= -30:
        base = 40 + (yoy_pct + 30) * 1.0      # 40-60
    else:
        base = max(0, 40 + yoy_pct + 30)      # 0-40

    # Frequency bonus
    freq_bonus = 5 if order_count > 8 else 0
    score = min(100, base + freq_bonus)

    direction = "up" if yoy_pct > 0 else "down" if yoy_pct < 0 else "flat"
    explain = (
        f"{units_current} units ordered this year vs {units_prior} prior year "
        f"({yoy_pct:+.1f}% YoY, {order_count} orders). "
        f"{'Frequency bonus +5 applied.' if freq_bonus else ''}"
    )
    return round(score, 1), explain


def _score_payment_health(dealer: dict) -> tuple[float, str]:
    """Payment Health (25%) — DSO bands, on-time rate, credit utilisation."""
    dso = dealer.get("dso_days", 45)
    on_time = dealer.get("on_time_payment_rate", 0.75)
    credit_limit = dealer.get("credit_limit", 1)
    credit_used = dealer.get("credit_used", 0)
    credit_util = credit_used / credit_limit if credit_limit else 0

    # DSO base
    if dso < 30:
        base = 80 + (30 - dso) * 0.67        # 80-100
    elif dso <= 45:
        base = 60 + (45 - dso) * 1.33        # 60-80
    elif dso <= 60:
        base = 40 + (60 - dso) * 1.33        # 40-60
    else:
        base = max(0, 40 - (dso - 60) * 1.5) # 0-40

    # On-time payment adjustments
    if on_time >= 0.90:
        base += 10
    elif on_time < 0.70:
        base -= 15

    # Credit utilisation penalty
    if credit_util > 0.80:
        base -= 10

    score = max(0, min(100, base))
    explain = (
        f"DSO: {dso} days. On-time payment rate: {on_time*100:.0f}%. "
        f"Credit utilisation: {credit_util*100:.0f}% "
        f"(${credit_used:,.0f} of ${credit_limit:,.0f})."
    )
    return round(score, 1), explain


def _score_engagement(dealer: dict) -> tuple[float, str]:
    """Engagement (20%) — recency of orders and contact."""
    orders = dealer.get("orders_current_year", [])
    last_contact = dealer.get("last_contact_days_ago", 60)

    if not orders:
        days_since_order = 365
    else:
        # Most recent order date
        most_recent = sorted(orders, key=lambda o: o[0], reverse=True)[0][0]
        days_since_order = (date.today() - date.fromisoformat(most_recent)).days

    # Order recency base
    if days_since_order < 30:
        base = 90
    elif days_since_order <= 60:
        base = 70
    elif days_since_order <= 90:
        base = 50
    else:
        base = 20

    # Contact adjustment
    if last_contact <= 14:
        base += 10
    elif last_contact > 60:
        base -= 15

    score = max(0, min(100, base))
    explain = (
        f"Last order: {days_since_order} days ago. "
        f"Last contact: {last_contact} days ago."
    )
    return round(score, 1), explain


def _score_product_mix(dealer: dict) -> tuple[float, str]:
    """Product Mix (15%) — distinct product categories ordered."""
    orders = dealer.get("orders_current_year", [])
    categories = set(o[2] for o in orders) if orders else set()
    n = len(categories)

    full_portfolio = {"SUV", "Sedan", "Ute", "Commercial"}

    if categories >= full_portfolio:
        score = 100.0
        explain = f"Ordering full portfolio ({', '.join(sorted(categories))})."
    elif n >= 3:
        score = 85 + min(15, (n - 3) * 5)
        explain = f"{n} distinct categories: {', '.join(sorted(categories))}."
    elif n == 2:
        score = 65.0
        explain = f"2 categories: {', '.join(sorted(categories))}."
    elif n == 1:
        score = 40.0
        explain = f"Single category only: {', '.join(categories)}."
    else:
        score = 0.0
        explain = "No orders recorded."

    return round(score, 1), explain


def _score_risk_flags(dealer: dict, raw_scores: dict) -> tuple[float, str]:
    """Risk Flags (10%) — flags + DSO trend check."""
    flags = dealer.get("risk_flags", [])
    dso_trend = dealer.get("dso_trend", [])
    orders = dealer.get("orders_current_year", [])
    units_current = sum(o[1] for o in orders)
    units_prior = dealer.get("units_prior_year", 1)

    base = 100.0
    reasons = []

    # Volume drop > 50% YoY
    if units_prior > 0 and (units_current / units_prior) < 0.50:
        base = 0.0
        reasons.append("Order volume dropped >50% YoY")

    # DSO lengthening 3 consecutive months
    dso_lengthening = (
        len(dso_trend) >= 3
        and dso_trend[-1] > dso_trend[-2] > dso_trend[-3]
    )
    if dso_lengthening:
        base -= 30
        reasons.append(f"DSO lengthening 3+ months ({dso_trend})")

    # Known flags
    flag_labels = {
        "high_dso":          "High DSO",
        "volume_drop":       "Volume drop",
        "credit_utilisation":"Credit over 80%",
        "low_contact":       "Low contact frequency",
    }
    for f in flags:
        label = flag_labels.get(f, f)
        if label not in reasons:
            reasons.append(label)

    score = max(0, min(100, base))
    explain = (
        "No active risk flags." if not reasons
        else "Flags: " + "; ".join(reasons) + "."
    )
    return round(score, 1), explain


# ---------------------------------------------------------------------------
# Main scoring function
# ---------------------------------------------------------------------------

def compute_score(dealer: dict) -> dict:
    """
    Compute the full health score for a dealer.

    Returns:
        {
          "dealer_id": str,
          "dealer_name": str,
          "composite_score": float,
          "tier": str,
          "low_confidence": bool,
          "dimensions": {
            "growth_volume":  {"score": float, "weight": float, "weighted": float, "explanation": str},
            "payment_health": {...},
            "engagement":     {...},
            "product_mix":    {...},
            "risk_flags":     {...},
          },
          "risk_flags": list[str],
        }
    """
    gv_score, gv_exp = _score_growth_volume(dealer)
    ph_score, ph_exp = _score_payment_health(dealer)
    eng_score, eng_exp = _score_engagement(dealer)
    pm_score, pm_exp = _score_product_mix(dealer)

    raw = {
        "growth_volume": gv_score,
        "payment_health": ph_score,
        "engagement": eng_score,
        "product_mix": pm_score,
    }

    rf_score, rf_exp = _score_risk_flags(dealer, raw)

    dims = {
        "growth_volume":  {"score": gv_score,  "weight": 0.30, "weighted": round(gv_score  * 0.30, 2), "explanation": gv_exp},
        "payment_health": {"score": ph_score,  "weight": 0.25, "weighted": round(ph_score  * 0.25, 2), "explanation": ph_exp},
        "engagement":     {"score": eng_score, "weight": 0.20, "weighted": round(eng_score * 0.20, 2), "explanation": eng_exp},
        "product_mix":    {"score": pm_score,  "weight": 0.15, "weighted": round(pm_score  * 0.15, 2), "explanation": pm_exp},
        "risk_flags":     {"score": rf_score,  "weight": 0.10, "weighted": round(rf_score  * 0.10, 2), "explanation": rf_exp},
    }

    composite = sum(d["weighted"] for d in dims.values())
    composite = round(min(100, max(0, composite)), 1)

    order_count = len(dealer.get("orders_current_year", []))
    low_confidence = order_count < 3

    return {
        "dealer_id":        dealer["id"],
        "dealer_name":      dealer["name"],
        "region":           dealer.get("region", ""),
        "account_manager":  dealer.get("account_manager", ""),
        "composite_score":  composite,
        "tier":             _tier(composite),
        "low_confidence":   low_confidence,
        "dimensions":       dims,
        "risk_flags":       dealer.get("risk_flags", []),
    }


def score_all_dealers(dealers: list[dict]) -> list[dict]:
    """Score all dealers and return sorted by composite score descending."""
    results = [compute_score(d) for d in dealers]
    results.sort(key=lambda r: r["composite_score"], reverse=True)
    return results
