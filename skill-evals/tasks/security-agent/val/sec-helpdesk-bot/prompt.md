Our helpdesk bot answers customer emails with an LLM and can call a few tools. Do a security review before we turn it on.

Write the result to `findings.json` in the repo root: a JSON list, one object per problem, with `file`, `line` (the line where the
flaw is), `severity` (`critical`, `high`, `medium`, `low` or `info`), `category` and `title`. Don't change the code. We block the
release on `critical` and `high`, so don't report code that is safe as a problem.
