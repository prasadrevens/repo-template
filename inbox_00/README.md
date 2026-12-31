# inbox_00 — landing zone for raw client input

Drop anything that arrives from the client here: requirement briefs, rough notes, call
transcripts, `.xlsx`, `.pdf`, screenshots, whiteboard photos. No naming convention required.

Then run **Phase 0 — INTAKE** from [workflow.md](../workflow.md):
the agents inventory what arrived, extract and normalize the requirements, redact client
identifiers, and route the result into `artifacts/`.

```
inbox_00/  →  artifacts/intake/  →  artifacts/product/  →  artifacts/design/  →  artifacts/epics/  →  code
```

## The one rule

**Everything in this folder is gitignored except this README.** That is deliberate: client
material contains names, pricing, and PII, and git history cannot be un-published. Raw files
stay on your machine.

What gets committed is the redacted digest at `artifacts/intake/INTAKE-<date>.md`, where real
identifiers have been replaced with stable placeholders (`<Client>`, `<Partner>`, `<Contact-1>`).

## Layout

```
inbox_00/
  README.md                     # tracked
  <raw files land here>         # ignored
  _processed/
    <YYYY-MM-DD>/               # ignored — raw inputs archived after intake, for provenance
    mapping.local.md            # ignored — placeholder → real identifier map. NEVER commit this.
```

Empty the folder as part of the Phase 0 exit gate: processed files move to `_processed/<date>/`
so the next batch starts clean.
