import time

from shop.gateway import GatewayError


def charge_order(order, gateway, sleep=time.sleep):
    """Charge an order once. Sets order["status"] to "paid" or "payment_failed"."""
    if order["status"] == "paid":
        return order["charge_id"]
    try:
        charge = gateway.create_charge(order["total_cents"], order["card_token"])
    except GatewayError:
        order["status"] = "payment_failed"
        raise
    order["status"] = "paid"
    order["charge_id"] = charge["id"]
    return charge["id"]
