from datetime import UTC, datetime, timedelta


def evaluate_return_eligibility(
    *,
    delivery_date: datetime | None,
    order_date: datetime | None,
    verified_rule: dict | None,
    reference_date: datetime | None = None,
) -> dict:
    """
    Deterministic return/replacement eligibility engine.
    Never fabricates a policy: if verified_rule is None, returns status='unknown'.
    """
    if not verified_rule:
        return {
            "eligibility_status": "unknown",
            "return_allowed": None,
            "replacement_allowed": None,
            "deadline": None,
            "days_remaining": None,
            "exceptions": [],
            "reason": "No verified return or replacement policy is available for this merchant/category.",
        }

    window_days = verified_rule.get("window_days")
    if window_days is None or int(window_days) < 0:
        return {
            "eligibility_status": "unknown",
            "return_allowed": verified_rule.get("refund_allowed"),
            "replacement_allowed": verified_rule.get("replacement_allowed"),
            "deadline": None,
            "days_remaining": None,
            "exceptions": verified_rule.get("exceptions", []),
            "reason": "Policy rule does not specify a valid return window.",
        }

    window_days = int(window_days)
    if window_days == 0:
        return {
            "eligibility_status": "non_returnable",
            "return_allowed": False,
            "replacement_allowed": bool(verified_rule.get("replacement_allowed", False)),
            "deadline": None,
            "days_remaining": 0,
            "exceptions": verified_rule.get("exceptions", []),
            "reason": "This category/item is marked non-returnable under the verified policy.",
        }

    deadline_from = verified_rule.get("deadline_from", "delivery_date")
    anchor = delivery_date if deadline_from == "delivery_date" else order_date
    if anchor is None:
        return {
            "eligibility_status": "unknown",
            "return_allowed": verified_rule.get("refund_allowed"),
            "replacement_allowed": verified_rule.get("replacement_allowed"),
            "deadline": None,
            "days_remaining": None,
            "exceptions": verified_rule.get("exceptions", []),
            "reason": f"Missing {deadline_from} needed to compute the exact deadline.",
        }

    if not isinstance(anchor, datetime):
        anchor = datetime(anchor.year, anchor.month, anchor.day, tzinfo=UTC)
    elif anchor.tzinfo is None:
        anchor = anchor.replace(tzinfo=UTC)

    deadline = anchor + timedelta(days=window_days)
    now = reference_date or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)

    delta_days = (deadline.date() - now.date()).days
    eligible = now <= deadline

    return {
        "eligibility_status": "eligible" if eligible else "expired",
        "return_allowed": bool(verified_rule.get("refund_allowed", False)) and eligible,
        "replacement_allowed": bool(verified_rule.get("replacement_allowed", False)) and eligible,
        "deadline": deadline.isoformat(),
        "days_remaining": max(0, delta_days) if eligible else 0,
        "exceptions": verified_rule.get("exceptions", []),
        "reason": (
            f"Within {window_days}-day window from {deadline_from}."
            if eligible
            else f"The {window_days}-day window from {deadline_from} expired on {deadline.date().isoformat()}."
        ),
    }
