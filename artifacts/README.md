# artifacts

Everything the delivery workflow produces. Each subdirectory is the output of one phase of
[../workflow.md](../workflow.md), and each feeds the next.

```
artifacts/
  intake/     INTAKE-<YYYY-MM-DD>.md   — redacted digest of an inbox_00 batch      (Phase 0)
  product/    BRD.md · PRD.md · TRD.md                                             (Phase 1)
  design/     HLD_<system>.md · LLD_<component>.md · openapi.yaml · init.sql
              design-spec.md · SECURITY_REQUIREMENTS.md · ADR/ · references/       (Phase 1)
  epics/      EPIC-<n>.md · EPIC-<n>-STORY-<m>.md                                  (Phase 2)
```

## Rules

1. **Traceability over prose.** Functional requirements get stable IDs (`FR-001`) in the PRD, and
   every downstream document references those same IDs. An artifact that can't be traced back to
   an intake digest — and forward to a story — is either unnecessary or unsourced.
2. **Redacted by default.** These files are committed. Real client names, contacts, endpoints,
   credentials, and commercial figures never appear here — only placeholders (`<Client>`,
   `<Partner>`, `<Contact-1>`). Raw material stays in `inbox_00/`, which is gitignored.
3. **`openapi.yaml` and `init.sql` are executable, not illustrative.** The spec must lint clean
   and is the source generated types come from; the schema must apply to an empty database.
   If either drifts from the code, one of them is a bug — fix it, don't document around it.
4. **Signed-off documents change deliberately.** New client input arrives via `inbox_00/` and
   Phase 0 surfaces the *delta* against an existing artifact for a human decision. Agents don't
   silently overwrite an approved document.
5. **Design decides, code implements.** `system-design-agent` and `design-agent` own what lands
   here; `backend-agent` and `frontend-agent` build to it. When code and artifact disagree, that
   is a Phase 4 finding, not something to paper over.

## For agents

Read the relevant artifact before writing code — the story in `epics/` links precisely to the
HLD section, LLD section, `openapi.yaml` operation IDs, and `init.sql` tables it depends on.
Don't re-derive architecture that has already been decided here, and don't invent scope the
artifacts don't ask for. See [../AGENTS.md](../AGENTS.md).
