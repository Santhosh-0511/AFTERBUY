from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np
from rapidfuzz import fuzz
from scipy.optimize import linear_sum_assignment


@dataclass(frozen=True)
class ReconciliationWeights:
    amount: float = 0.40
    reference: float = 0.25
    merchant: float = 0.20
    date: float = 0.15


def _amount_similarity(expected_minor: int, actual_minor: int) -> float:
    if expected_minor <= 0 or actual_minor <= 0:
        return 0.0
    diff = abs(expected_minor - actual_minor)
    if diff == 0:
        return 1.0
    ratio = diff / max(expected_minor, actual_minor)
    return max(0.0, 1.0 - ratio * 5.0)


def _reference_similarity(expected_ref: str | None, tx_ref: str | None, tx_desc: str) -> float:
    if not expected_ref:
        return 0.0
    ref_norm = expected_ref.strip().lower()
    if tx_ref and tx_ref.strip().lower() == ref_norm:
        return 1.0
    if ref_norm in tx_desc.lower():
        return 0.95
    if tx_ref:
        return fuzz.ratio(ref_norm, tx_ref.strip().lower()) / 100.0
    return 0.0


def _merchant_similarity(merchant_name: str, tx_desc: str) -> float:
    if not merchant_name or not tx_desc:
        return 0.0
    return fuzz.partial_ratio(merchant_name.strip().lower(), tx_desc.strip().lower()) / 100.0


def _date_similarity(init_date: datetime, tx_date: datetime) -> float:
    if init_date.tzinfo is None:
        init_date = init_date.replace(tzinfo=UTC)
    if tx_date.tzinfo is None:
        tx_date = tx_date.replace(tzinfo=UTC)
    delta_days = (tx_date.date() - init_date.date()).days
    if delta_days < -1:
        return 0.0
    if delta_days <= 7:
        return 1.0
    if delta_days <= 30:
        return max(0.2, 1.0 - (delta_days - 7) / 30.0)
    return 0.0


def score_refund_transaction_pair(
    refund: dict,
    tx: dict,
    weights: ReconciliationWeights = ReconciliationWeights(),
) -> tuple[float, str]:
    """
    Deterministic weighted scoring for a (refund, transaction) pair.
    Returns (score, matching_method).
    """
    if refund["currency"] != tx["currency"]:
        return 0.0, "currency_mismatch"

    # High-confidence exact reference + exact amount path
    exp_ref = (refund.get("external_reference") or "").strip().lower()
    tx_ref = (tx.get("reference") or "").strip().lower()
    if (
        exp_ref
        and tx_ref
        and exp_ref == tx_ref
        and refund["expected_amount_minor"] == tx["amount_minor"]
    ):
        return 1.0, "exact_reference"

    amt_sim = _amount_similarity(refund["expected_amount_minor"], tx["amount_minor"])
    ref_sim = _reference_similarity(
        refund.get("external_reference"), tx.get("reference"), tx.get("merchant_description", "")
    )
    merch_sim = _merchant_similarity(refund["merchant_name"], tx.get("merchant_description", ""))
    date_sim = _date_similarity(refund["initiation_date"], tx["transaction_date"])

    score = (
        weights.amount * amt_sim
        + weights.reference * ref_sim
        + weights.merchant * merch_sim
        + weights.date * date_sim
    )
    return round(float(score), 4), "weighted_bipartite"


def match_refunds_bipartite(
    refunds: list[dict],
    transactions: list[dict],
    weights: ReconciliationWeights = ReconciliationWeights(),
    min_threshold: float = 0.55,
) -> list[dict]:
    """
    One-to-one maximum-weight bipartite matching using scipy.optimize.linear_sum_assignment.
    Ensures each transaction is assigned to at most one refund.
    """
    if not refunds or not transactions:
        return []

    n_r = len(refunds)
    n_t = len(transactions)
    score_matrix = np.zeros((n_r, n_t), dtype=float)
    method_matrix: list[list[str]] = [[""] * n_t for _ in range(n_r)]

    for i, r in enumerate(refunds):
        for j, t in enumerate(transactions):
            s, method = score_refund_transaction_pair(r, t, weights)
            score_matrix[i, j] = s
            method_matrix[i][j] = method

    row_ind, col_ind = linear_sum_assignment(-score_matrix)
    matches: list[dict] = []
    for i, j in zip(row_ind, col_ind, strict=False):
        score = float(score_matrix[i, j])
        if score >= min_threshold:
            matches.append(
                {
                    "refund_id": refunds[i]["id"],
                    "transaction_id": transactions[j]["id"],
                    "matched_amount_minor": transactions[j]["amount_minor"],
                    "confidence_score": score,
                    "matching_method": method_matrix[i][j],
                    "verification_status": (
                        "CONFIRMED" if score >= 0.85 else "PENDING_CONFIRMATION"
                    ),
                }
            )
    return matches
