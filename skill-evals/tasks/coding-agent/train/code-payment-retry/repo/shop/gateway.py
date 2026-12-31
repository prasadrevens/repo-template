class GatewayError(Exception):
    pass


class GatewayTimeout(GatewayError):
    pass


class CardDeclined(GatewayError):
    pass


class RateLimited(GatewayError):
    def __init__(self, retry_after):
        super().__init__(f"retry after {retry_after}s")
        self.retry_after = retry_after


class Gateway:
    """Interface of the provider client."""

    def create_charge(self, amount_cents, token, idempotency_key=None):
        raise NotImplementedError
