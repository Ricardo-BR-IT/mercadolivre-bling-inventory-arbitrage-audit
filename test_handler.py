import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "sku_id": "ML-BR-99283-X",
        "current_sale_price": 249.9,
        "bling_landed_cost": 112.5,
        "shipping_subsidy_impact": -12.4,
        "marketplace_fee_rate": 0.16,
        "tax_regime_multiplier": 1.045
    }

def test_sync_bling_cost_basis_invariants(base_payload):
    ctx = {"access_token": "test_token_123"}
    result = execute_action("sync_bling_cost_basis", base_payload, ctx)
    
    assert result["synced"] is True
    assert result["remote_sync_enabled"] is True
    assert result["sku"] == "ML-BR-99283-X"
    assert "timestamp" in result

def test_margin_calculation_logic(base_payload):
    # Test profitable scenario
    result = execute_action("calculate_real_time_margin", base_payload, {})
    assert result["status"] == "PROFITABLE"
    assert result["net_profit"] > 0
    assert "breakdown" in result
    
    # Test zombie scenario (high cost)
    zombie_payload = base_payload.copy()
    zombie_payload["current_sale_price"] = 50.0
    zombie_payload["bling_landed_cost"] = 100.0
    
    zombie_result = execute_action("calculate_real_time_margin", zombie_payload, {})
    assert zombie_result["status"] == "ZOMBIE_SKU"
    
    # Test alert trigger
    alert_result = execute_action("trigger_price_adjustment_alert", zombie_payload, {})
    assert alert_result["alert_required"] is True
    assert alert_result["recommended_adjustment"] == 125.0

def test_handle_webhook_integration():
    ctx = {"tenant_id": "org_001"}
    payload = {"sku_id": "ML-BR-12345-A", "current_sale_price": 100.0}
    
    # Valid event
    res = handle_webhook("order.created", payload, ctx)
    assert res["handled"] is True
    assert res["event_type"] == "order.created"
    assert "data" in res
    
    # Invalid event
    res_invalid = handle_webhook("unknown.event", {}, ctx)
    assert res_invalid["handled"] is False
    assert res_invalid["reason"] == "Unsupported event"

def test_boundary_and_resilience():
    # Zero values
    zero_payload = {"current_sale_price": 0, "bling_landed_cost": 0}
    res = execute_action("calculate_real_time_margin", zero_payload, {})
    assert res["margin_percentage"] == 0.0
    assert res["status"] == "ZOMBIE_SKU"
    
    # Malformed payload
    with pytest.raises(ValueError):
        execute_action("calculate_real_time_margin", "not_a_dict", {})
        
    # Missing keys (defaults to 0)
    empty_res = execute_action("calculate_real_time_margin", {}, {})
    assert empty_res["net_profit"] == 0.0
    
    # String inputs for numbers
    str_payload = {"current_sale_price": "200.50", "bling_landed_cost": "100.25"}
    res_str = execute_action("calculate_real_time_margin", str_payload, {})
    assert res_str["net_profit"] > 0

def test_webhook_payment_failed():
    res = handle_webhook("invoice.payment_failed", {}, {})
    assert res["handled"] is True
    assert res["data"]["action"] == "suspend_sync"
    assert res["data"]["severity"] == "high"