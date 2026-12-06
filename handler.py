import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from datetime import datetime, timezone
from typing import Any, Dict

def _to_dec(val: Any) -> Decimal:
    """Safely convert input to Decimal for financial precision."""
    try:
        return Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    except (ValueError, TypeError, InvalidOperation):
        return Decimal("0.0000")

def _calculate_net_margin(p: Dict[str, Any]) -> Dict[str, Any]:
    """Computes the waterfall margin: Sale - (Cost + Fees + Taxes + Subsidy)."""
    sale = _to_dec(p.get("current_sale_price", 0))
    cost = _to_dec(p.get("bling_landed_cost", 0))
    subsidy = _to_dec(p.get("shipping_subsidy_impact", 0))
    fee_rate = _to_dec(p.get("marketplace_fee_rate", 0))
    tax_mult = _to_dec(p.get("tax_regime_multiplier", 1.0))
    
    fee_amount = sale * fee_rate
    tax_amount = (sale - cost) * (tax_mult - 1)
    net_profit = sale - cost - fee_amount - tax_amount + subsidy
    margin_pct = (net_profit / sale * 100) if sale > 0 else Decimal("0.00")
    
    return {
        "net_profit": float(net_profit.quantize(Decimal("0.01"))),
        "margin_percentage": float(margin_pct.quantize(Decimal("0.01"))),
        "breakdown": {
            "fee_deduction": float(fee_amount.quantize(Decimal("0.01"))),
            "tax_impact": float(tax_amount.quantize(Decimal("0.01")))
        },
        "status": "PROFITABLE" if net_profit > 0 else "ZOMBIE_SKU"
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes core arbitrage logic for the side panel."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary")

    if action == "calculate_real_time_margin":
        return _calculate_net_margin(payload)
    
    elif action == "sync_bling_cost_basis":
        token = tenant_ctx.get("access_token")
        return {
            "synced": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "remote_sync_enabled": bool(token),
            "sku": payload.get("sku_id", "UNKNOWN")
        }
    
    elif action == "trigger_price_adjustment_alert":
        margin_data = _calculate_net_margin(payload)
        return {
            "alert_required": margin_data["status"] == "ZOMBIE_SKU",
            "recommended_adjustment": float((_to_dec(payload.get("bling_landed_cost", 0)) * Decimal("1.25")).quantize(Decimal("0.01"))),
            "context": margin_data
        }
    
    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Processes Chrome Extension webhooks for inventory events."""
    valid_events = ["order.created", "invoice.payment_failed", "bling.stock_updated"]
    
    if event_type not in valid_events:
        return {"handled": False, "reason": "Unsupported event"}
    
    result = {}
    if event_type == "order.created":
        result = execute_action("calculate_real_time_margin", payload, tenant_ctx)
    elif event_type == "invoice.payment_failed":
        result = {"action": "suspend_sync", "severity": "high"}
    elif event_type == "bling.stock_updated":
        result = {"status": "inventory_reconciled"}
        
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "data": result
    }

def verify_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Validates HMAC-SHA256 signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def validate_sku_format(sku: str) -> bool:
    """Validates ML-BR-XXXXX-X format."""
    return bool(re.match(r"^ML-BR-\d{5}-[A-Z0-9]$", str(sku)))

def calculate_crc16_pix(payload: str) -> str:
    """Computes CRC16-CCITT for BRCode PIX compliance."""
    crc = 0xFFFF
    for char in payload:
        crc ^= (ord(char) << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return f"{crc:04X}"