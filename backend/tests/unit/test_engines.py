from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.agents.service import redact_pii
from app.documents.extractor import parse_invoice_text
from app.policies.engine import evaluate_return_eligibility
from app.refunds.reconciler import match_refunds_bipartite


def test_return_eligibility_never_fabricates_policy():
    res = evaluate_return_eligibility(
        delivery_date=datetime.now(UTC) - timedelta(days=2),
        order_date=datetime.now(UTC) - timedelta(days=4),
        verified_rule=None,
    )
    assert res["eligibility_status"] == "unknown"
    assert res["return_allowed"] is None


def test_return_eligibility_seven_day_replacement():
    delivery = datetime(2026, 12, 25, 10, 0, tzinfo=UTC)
    rule = {
        "window_days": 7,
        "deadline_from": "delivery_date",
        "replacement_allowed": True,
        "refund_allowed": False,
        "exceptions": ["physical_damage"],
    }
    inside = evaluate_return_eligibility(
        delivery_date=delivery,
        order_date=delivery - timedelta(days=2),
        verified_rule=rule,
        reference_date=datetime(2026, 12, 30, 10, 0, tzinfo=UTC),
    )
    assert inside["eligibility_status"] == "eligible"
    assert inside["replacement_allowed"] is True
    assert inside["return_allowed"] is False
    assert inside["days_remaining"] == 2

    outside = evaluate_return_eligibility(
        delivery_date=delivery,
        order_date=delivery - timedelta(days=2),
        verified_rule=rule,
        reference_date=datetime(2027, 1, 5, 10, 0, tzinfo=UTC),
    )
    assert outside["eligibility_status"] == "expired"
    assert outside["replacement_allowed"] is False


def test_bipartite_refund_matching_is_one_to_one():
    now = datetime(2026, 12, 10, tzinfo=UTC)
    r1_id, r2_id = uuid4(), uuid4()
    t1_id, t2_id = uuid4(), uuid4()

    refunds = [
        {
            "id": r1_id,
            "merchant_name": "Amazon",
            "expected_amount_minor": 349900,
            "currency": "INR",
            "initiation_date": now,
            "external_reference": "REF-111",
        },
        {
            "id": r2_id,
            "merchant_name": "Flipkart",
            "expected_amount_minor": 129900,
            "currency": "INR",
            "initiation_date": now,
            "external_reference": "REF-222",
        },
    ]
    txs = [
        {
            "id": t1_id,
            "amount_minor": 129900,
            "currency": "INR",
            "transaction_date": now + timedelta(days=2),
            "merchant_description": "FLIPKART REFUND",
            "reference": "REF-222",
        },
        {
            "id": t2_id,
            "amount_minor": 349900,
            "currency": "INR",
            "transaction_date": now + timedelta(days=3),
            "merchant_description": "AMAZON PAY REFUND",
            "reference": "REF-111",
        },
    ]

    matches = match_refunds_bipartite(refunds, txs)
    assert len(matches) == 2
    by_refund = {m["refund_id"]: m for m in matches}
    assert by_refund[r1_id]["transaction_id"] == t2_id
    assert by_refund[r1_id]["confidence_score"] == 1.0
    assert by_refund[r2_id]["transaction_id"] == t1_id
    assert by_refund[r2_id]["matching_method"] == "exact_reference"


def test_deterministic_invoice_parser_and_pii_redaction():
    text = (
        "Sold By: Amazon Retail\n"
        "Order ID: AMZ-987654\n"
        "Invoice No: INV-2026-01\n"
        "Order Date: 2026-12-20\n"
        "Item: Sony WH-1000XM5 Headphones\n"
        "Grand Total: INR 24,990.00\n"
    )
    fields, scores = parse_invoice_text(text)
    assert fields["merchant_name"] == "Amazon Retail"
    assert fields["external_order_id"] == "AMZ-987654"
    assert fields["currency"] == "INR"
    assert fields["total_amount_minor"] == 2499000
    assert scores["total_amount_minor"] > 0.8

    redacted = redact_pii("Contact john.doe@example.com or 9876543210")
    assert "john.doe@example.com" not in redacted
    assert "9876543210" not in redacted


async def test_langgraph_support_workflow_deterministic_fallback():
    from app.agents.workflows import support_workflow

    result = await support_workflow.ainvoke(
        {
            "product_name": "Sony WH-1000XM5",
            "merchant_name": "Amazon Retail",
            "order_ref": "AMZ-987654",
            "serial_number": "SN-12345",
            "issue_description": "Left earcup audio cut out.",
            "user_display_name": "Santhosh",
            "eligibility": {
                "eligibility_status": "eligible",
                "reason": "Within 30-day return window.",
            },
            "active_warranty_provider": "Sony Care",
            "active_warranty_end_date": "2027-12-26",
            "linked_invoice_filename": "invoice.pdf",
            "allow_llm": False,
            "checklist": [],
            "draft_message": "",
            "used_llm": False,
            "token_usage": {},
        }
    )

    assert result["used_llm"] is False
    assert isinstance(result["checklist"], list)
    assert len(result["checklist"]) >= 3
    assert "Sony WH-1000XM5" in result["draft_message"]
    assert "AMZ-987654" in result["draft_message"]
    assert "Within 30-day return window." in result["draft_message"]

