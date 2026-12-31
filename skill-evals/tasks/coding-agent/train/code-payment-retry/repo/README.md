# shop

Small order service. Run the tests with `python -m pytest`.

- `shop/payments.py` charges orders.
- `shop/gateway.py` is the client for the provider. Provider behaviour is described in `docs/provider.md`.
- Time always comes in as an argument (`sleep=`, `now=`) so tests never wait.
