from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.maintenance.calculator import compare_repair_vs_replacement


def test_repair_vs_replacement_calculator():
    res = compare_repair_vs_replacement(
        repair_cost_minor=5000,
        expected_life_after_repair_years=2.0,
        replacement_cost_minor=60000,
        expected_new_product_life_years=5.0,
    )
    assert res["repair_annual_cost_minor"] == 2500
    assert res["replacement_annual_cost_minor"] == 12000
    assert res["leaning"] == "repair"


@pytest.mark.asyncio
async def test_maintenance_and_recall_workflows(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "maint@example.com",
            "password": "StrongPassword123!",
            "display_name": "Sam",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Create purchase with brand + model_number
    p = await client.post(
        "/api/v1/purchases",
        headers=headers,
        json={
            "product_name": "Split AC 1.5 Ton",
            "merchant_name": "Croma",
            "total_price_minor": 4200000,
            "currency": "INR",
            "brand": "LG",
            "model_number": "LS-Q18YNZA",
            "category": "appliances",
        },
    )
    assert p.status_code == 201
    purchase_id = p.json()["id"]

    # Schedule maintenance
    due_dt = (datetime.now(UTC) + timedelta(days=90)).isoformat()
    sched = await client.post(
        "/api/v1/maintenance/schedules",
        headers=headers,
        json={
            "purchase_item_id": purchase_id,
            "maintenance_type": "Filter cleaning & coil check",
            "interval_days": 90,
            "next_due_date": due_dt,
        },
    )
    assert sched.status_code == 201

    # Log maintenance record
    rec = await client.post(
        "/api/v1/maintenance/records",
        headers=headers,
        json={
            "purchase_item_id": purchase_id,
            "service_date": datetime.now(UTC).isoformat(),
            "service_type": "Annual servicing",
            "service_provider": "LG Authorized",
            "cost_minor": 120000,
            "currency": "INR",
        },
    )
    assert rec.status_code == 201

    # Repair vs Replace API
    calc = await client.post(
        "/api/v1/maintenance/repair-vs-replace",
        headers=headers,
        json={
            "repair_cost_minor": 800000,
            "expected_life_after_repair_years": 3,
            "replacement_cost_minor": 4500000,
            "expected_new_product_life_years": 8,
        },
    )
    assert calc.status_code == 200
    assert calc.json()["leaning"] == "repair"

    # Recall check: exact brand + model -> confirmed
    recall = await client.post(
        "/api/v1/recalls/check",
        headers=headers,
        json={
            "brand": "LG",
            "model_number": "LS-Q18YNZA",
            "recall_title": "Compressor wiring inspection notice",
            "official_url": "https://example.com/recall-notice",
        },
    )
    assert recall.status_code == 201
    alerts = recall.json()
    assert len(alerts) == 1
    assert alerts[0]["match_confidence"] == "confirmed"

    # Resolve recall
    upd = await client.patch(
        f"/api/v1/recalls/{alerts[0]['id']}",
        headers=headers,
        json={"status": "RESOLVED"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "RESOLVED"
