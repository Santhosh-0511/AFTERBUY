from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_full_mvp_post_purchase_journey(client: AsyncClient):
    # 1. Register user
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "journey@example.com",
            "password": "StrongPassword123!",
            "display_name": "Jordan",
            "preferred_currency": "INR",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. Upload invoice text document + test duplicate detection
    invoice_bytes = (
        b"Sold By: Amazon\n"
        b"Order ID: ORD-555123\n"
        b"Order Date: 2026-12-20\n"
        b"Item: Wireless Headphones\n"
        b"Grand Total: INR 3499.00\n"
    )
    up1 = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("headphones.txt", invoice_bytes, "text/plain")},
    )
    assert up1.status_code == 201, up1.text
    doc_id = up1.json()["id"]
    assert up1.json()["duplicate_of_id"] is None

    up2 = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("headphones_copy.txt", invoice_bytes, "text/plain")},
    )
    assert up2.status_code == 201
    assert up2.json()["duplicate_of_id"] == doc_id

    # 3. Confirm extraction -> creates PurchaseItem
    delivery_dt = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    confirm = await client.post(
        f"/api/v1/documents/{doc_id}/confirm-extraction",
        headers=headers,
        json={
            "product_name": "Wireless Headphones",
            "merchant_name": "Amazon",
            "total_amount_minor": 349900,
            "currency": "INR",
            "external_order_id": "ORD-555123",
            "delivery_date": delivery_dt,
            "category": "electronics",
        },
    )
    assert confirm.status_code == 201, confirm.text
    purchase_id = confirm.json()["id"]

    # 4. Return eligibility is 'unknown' before adding a verified policy
    elig_unknown = await client.get(
        f"/api/v1/purchases/{purchase_id}/return-eligibility", headers=headers
    )
    assert elig_unknown.status_code == 200
    assert elig_unknown.json()["eligibility_status"] == "unknown"

    # 5. Add verified 7-day replacement policy & check eligibility
    pol = await client.post(
        "/api/v1/policies",
        headers=headers,
        json={
            "merchant_name": "Amazon",
            "policy_type": "replacement",
            "product_category": "electronics",
            "rule": {
                "window_days": 7,
                "deadline_from": "delivery_date",
                "replacement_allowed": True,
                "refund_allowed": False,
                "exceptions": ["physical_damage"],
            },
        },
    )
    assert pol.status_code == 201

    elig_ok = await client.get(
        f"/api/v1/purchases/{purchase_id}/return-eligibility", headers=headers
    )
    assert elig_ok.status_code == 200
    assert elig_ok.json()["eligibility_status"] == "eligible"
    assert elig_ok.json()["replacement_allowed"] is True

    # 6. Add warranty (also schedules 30-day reminder)
    war = await client.post(
        "/api/v1/warranties",
        headers=headers,
        json={
            "purchase_item_id": purchase_id,
            "provider": "Sony India",
            "warranty_type": "manufacturer",
            "start_date": datetime.now(UTC).isoformat(),
            "end_date": (datetime.now(UTC) + timedelta(days=365)).isoformat(),
            "coverage": ["manufacturing_defects"],
            "exclusions": ["liquid_damage"],
        },
    )
    assert war.status_code == 201

    # 7. Create refund, import CSV bank statement, and reconcile
    ref = await client.post(
        "/api/v1/refunds",
        headers=headers,
        json={
            "merchant_name": "Amazon",
            "expected_amount_minor": 349900,
            "currency": "INR",
            "external_reference": "UTR-998877",
        },
    )
    assert ref.status_code == 201

    csv_data = (
        "date,amount,currency,description,reference\n"
        f"{datetime.now(UTC).date().isoformat()},3499.00,INR,AMAZON SELLER REFUND,UTR-998877\n"
    ).encode()
    imp = await client.post(
        "/api/v1/transactions/import",
        headers=headers,
        files={"file": ("bank.csv", csv_data, "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["imported"] == 1

    rec = await client.post("/api/v1/refunds/reconcile", headers=headers)
    assert rec.status_code == 200
    matches = rec.json()
    assert len(matches) == 1
    assert matches[0]["verification_status"] == "CONFIRMED"

    # 8. Prepare customer support request (deterministic fallback without OpenAI key)
    sup = await client.post(
        "/api/v1/agents/prepare-support-request",
        headers=headers,
        json={
            "purchase_item_id": purchase_id,
            "issue_description": "Left earcup speaker stopped working.",
        },
    )
    assert sup.status_code == 201
    assert sup.json()["status"] == "DRAFT_READY"
    assert len(sup.json()["evidence_refs"]) >= 2

    # 9. Verify real analytics overview & mark-all-read
    ov = await client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_purchases"] == 1
    assert ov.json()["total_value_minor"] == 349900
    assert ov.json()["reconciled_refunds_minor"] == 349900
    assert ov.json()["active_warranties"] == 1

    mark_all = await client.post("/api/v1/notifications/read-all", headers=headers)
    assert mark_all.status_code == 200
    assert mark_all.json()["marked_read"] >= 1
