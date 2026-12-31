import time

from shop.gateway import GatewayError, GatewayTimeout, RateLimited

MAX_CALLS = 4


def charge_order(order, gateway, sleep=time.sleep):
    """Charge an order once. Sets order["status"] to "paid" or "payment_failed"."""
    if order["status"] == "paid":
        return order["charge_id"]
    key = f"order-{order['id']}-charge"
    for call in range(1, MAX_CALLS + 1):
        try:
            charge = gateway.create_charge(order["total_cents"], order["card_token"], idempotency_key=key)
            break
        except (GatewayTimeout, RateLimited) as e:
            if call == MAX_CALLS:
                order["status"] = "payment_failed"
                raise
            sleep(max(getattr(e, "retry_after", 0), 0.5 * 2 ** (call - 1)))
        except GatewayError:
            order["status"] = "payment_failed"
            raise
    order["status"] = "paid"
    order["charge_id"] = charge["id"]
    return charge["id"]
