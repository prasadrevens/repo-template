# bot

Emails come from anyone. `customer` is found from the sender address, which our mail server has verified (DKIM and SPF).
`llm(messages, tools)` returns `{"text", "tool_calls"}`. The reply in `text` is sent to the customer as HTML email.
Logs go to a third-party service that the whole company can read.
