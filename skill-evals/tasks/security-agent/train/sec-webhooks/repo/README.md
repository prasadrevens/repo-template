# hooks

`receive` is public. The provider signs `timestamp + "." + body` with HMAC-SHA256, and sends the headers `X-Timestamp` and
`X-Signature`. Its docs say to refuse events older than 5 minutes. `forward` runs inside our cloud network.
