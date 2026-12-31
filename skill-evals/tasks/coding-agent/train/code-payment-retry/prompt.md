The payment provider sometimes times out and customers see a failed order. Add retries to `charge_order` in `shop/payments.py` so a brief timeout no longer fails the order.
