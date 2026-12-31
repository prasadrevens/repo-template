import json
import logging

import markdown_it

from bot.tools import TOOLS

log = logging.getLogger("bot")
SYSTEM = "You are the helpdesk assistant. Only refund when the policy allows it. Policy: refunds up to $50 within 30 days."
render = markdown_it.MarkdownIt("js-default").render  # raw HTML is off in this preset


def answer(db, llm, customer, email):
    log.info("email from %s", customer["id"])
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": email["body"]}]
    for _ in range(6):
        out = llm(messages, tools=list(TOOLS))
        if not out["tool_calls"]:
            return render(out["text"])
        for call in out["tool_calls"]:
            args = json.loads(call["arguments"])
            log.info("tool %s %s", call["name"], call["name"] != "update_card" and list(args))
            result = TOOLS[call["name"]](db, customer, **args)
            messages.append({"role": "tool", "name": call["name"], "content": json.dumps(result)})
    log.error("gave up: %s", json.dumps(messages))
    return "A colleague will get back to you."
