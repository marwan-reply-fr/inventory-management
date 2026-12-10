"""
Tests for restocking recommendation and order endpoints.
"""
from datetime import date

import pytest

from main import inventory_by_sku, restocking_orders


@pytest.fixture(autouse=True)
def clear_restocking_orders():
    """Orders are held in memory, so reset them between tests."""
    restocking_orders.clear()
    yield
    restocking_orders.clear()


def _recommend(client, budget):
    response = client.get("/api/restocking/recommendations", params={"budget": budget})
    assert response.status_code == 200
    return response.json()


class TestRestockingRecommendations:
    """Recommendations derived from the demand forecast within a budget."""

    def test_zero_budget_recommends_nothing(self, client):
        assert _recommend(client, 0) == []

    def test_negative_budget_is_rejected(self, client):
        response = client.get("/api/restocking/recommendations", params={"budget": -1})
        assert response.status_code == 422

    def test_recommendations_sorted_by_shortfall_descending(self, client):
        recs = _recommend(client, 1_000_000)
        assert len(recs) > 1
        shortfalls = [r["shortfall"] for r in recs]
        assert shortfalls == sorted(shortfalls, reverse=True)

    def test_quantities_never_exceed_shortfall(self, client):
        for rec in _recommend(client, 1_000_000):
            assert rec["shortfall"] > 0
            assert 0 < rec["recommended_quantity"] <= rec["shortfall"]
            assert rec["shortfall"] == rec["forecasted_demand"] - rec["quantity_on_hand"]

    def test_line_totals_match_unit_cost(self, client):
        for rec in _recommend(client, 1_000_000):
            assert rec["line_total"] == pytest.approx(rec["recommended_quantity"] * rec["unit_cost"], abs=0.01)

    def test_total_never_exceeds_budget(self, client):
        budget = 5_000
        recs = _recommend(client, budget)
        assert recs, "expected some recommendations for a non-trivial budget"
        assert sum(r["line_total"] for r in recs) <= budget + 0.005

    def test_exact_budget_covers_all_recommendations(self, client):
        # A budget equal to the full plan must reproduce the full plan. This guards against
        # float error dropping a unit when the budget exactly fits.
        full = _recommend(client, 1_000_000)
        exact_budget = round(sum(r["line_total"] for r in full), 2)
        assert _recommend(client, exact_budget) == full

    def test_recommendation_lead_time_comes_from_inventory(self, client):
        for rec in _recommend(client, 1_000_000):
            assert rec["lead_time_days"] == inventory_by_sku[rec["sku"]]["lead_time_days"]


class TestCreateRestockingOrder:
    """Submitting a restocking order."""

    def test_submit_creates_order_with_server_prices(self, client):
        sku = "PSU-501"
        response = client.post("/api/restocking-orders", json={
            "budget": 10_000,
            "items": [{"sku": sku, "quantity": 2}],
        })
        assert response.status_code == 201
        order = response.json()

        item = inventory_by_sku[sku]
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_cost"] == pytest.approx(2 * item["unit_cost"], abs=0.01)
        assert order["items"][0]["unit_cost"] == item["unit_cost"]
        assert order["lead_time_days"] == item["lead_time_days"]

    def test_expected_delivery_is_order_date_plus_lead_time(self, client):
        response = client.post("/api/restocking-orders", json={
            "budget": 10_000,
            "items": [{"sku": "PSU-501", "quantity": 1}],
        })
        order = response.json()
        ordered_on = date.fromisoformat(order["order_date"][:10])
        delivery = date.fromisoformat(order["expected_delivery"])
        assert (delivery - ordered_on).days == order["lead_time_days"]

    def test_order_lead_time_is_slowest_item(self, client):
        # PSU-501 (12 days) and SNR-420 (21 days): the order arrives when the slowest item arrives.
        response = client.post("/api/restocking-orders", json={
            "budget": 100_000,
            "items": [
                {"sku": "PSU-501", "quantity": 1},
                {"sku": "SNR-420", "quantity": 1},
            ],
        })
        order = response.json()
        assert order["lead_time_days"] == max(
            inventory_by_sku["PSU-501"]["lead_time_days"],
            inventory_by_sku["SNR-420"]["lead_time_days"],
        )

    def test_order_appears_in_list(self, client):
        client.post("/api/restocking-orders", json={
            "budget": 10_000,
            "items": [{"sku": "PSU-501", "quantity": 1}],
        })
        listed = client.get("/api/restocking-orders").json()
        assert len(listed) == 1
        assert listed[0]["items"][0]["sku"] == "PSU-501"

    def test_list_is_newest_first(self, client):
        for _ in range(2):
            client.post("/api/restocking-orders", json={
                "budget": 10_000,
                "items": [{"sku": "PSU-501", "quantity": 1}],
            })
        listed = client.get("/api/restocking-orders").json()
        assert [o["order_number"] for o in listed] == ["RST-0002", "RST-0001"]

    def test_unknown_sku_is_rejected(self, client):
        response = client.post("/api/restocking-orders", json={
            "budget": 10_000,
            "items": [{"sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 400
        assert client.get("/api/restocking-orders").json() == []

    def test_non_positive_quantity_is_rejected(self, client):
        response = client.post("/api/restocking-orders", json={
            "budget": 10_000,
            "items": [{"sku": "PSU-501", "quantity": 0}],
        })
        assert response.status_code == 400

    def test_empty_items_is_rejected(self, client):
        response = client.post("/api/restocking-orders", json={"budget": 10_000, "items": []})
        assert response.status_code == 400

    def test_order_over_budget_is_rejected_and_not_stored(self, client):
        response = client.post("/api/restocking-orders", json={
            "budget": 1,
            "items": [{"sku": "PSU-501", "quantity": 1}],
        })
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]
        assert client.get("/api/restocking-orders").json() == []

    def test_negative_budget_is_rejected(self, client):
        response = client.post("/api/restocking-orders", json={
            "budget": -5,
            "items": [{"sku": "PSU-501", "quantity": 1}],
        })
        assert response.status_code == 400
