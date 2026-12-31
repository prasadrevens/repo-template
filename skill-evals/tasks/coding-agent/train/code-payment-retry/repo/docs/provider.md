# Provider notes

- `POST /charges` can time out *after* the money has moved. The provider treats two calls with the same
  `idempotency_key` as one charge, and returns the first result. Without a key every call is a new charge.
- Keys are remembered for 24 hours and may be up to 64 characters.
- `CardDeclined` is final. Asking again counts against the merchant's fraud score.
- `RateLimited` carries `retry_after` in seconds. Calling earlier extends the block.
- The provider asks clients to make at most 4 calls for one charge.
