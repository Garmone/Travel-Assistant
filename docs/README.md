# Project memory

Where each kind of knowledge lives. Agents: read only what the task needs.

| Question | Where |
|---|---|
| What does it do, how do I run it, and what is the design (pages, tables, routes)? | [`../README.md`](../README.md) |
| How do we build it (stack, conventions, commands)? | [`../CLAUDE.md`](../CLAUDE.md) |
| Why was X chosen over Y? | [`adr/`](adr/): one file per decision |
| What is a planned feature meant to do? | [`prd/`](prd/): one file per larger feature |
| How does a complex feature work inside? | [`design/`](design/) |
| What's in progress and what comes next? | [`roadmap.md`](roadmap.md) |
| What changed in each release? | [`../CHANGELOG.md`](../CHANGELOG.md) |
| How do I do a manual operation? | [`runbooks/`](runbooks/): one per operation done more than once |
| What does the course require? | `../Final_Project_Brief.pdf` |

## Current docs

**PRDs:** [0001 Accounts](prd/0001-accounts.md) · [0002 Trips](prd/0002-trips.md) · [0003 Itinerary generation](prd/0003-itinerary-generation.md) · [0004 Tests and CI](prd/0004-tests-and-ci.md)

**ADRs:** [0001 Record decisions as ADRs](adr/0001-record-decisions-as-adrs.md) · [0002 Stack](adr/0002-stack.md) · [0003 Vanilla front-end](adr/0003-vanilla-frontend-served-by-fastapi.md) · [0004 JWT in HttpOnly cookie](adr/0004-jwt-in-httponly-cookie.md) · [0005 Groq with fake model](adr/0005-groq-with-fake-model.md) · [0006 SSE, save on completion](adr/0006-sse-streaming-save-on-completion.md) · [0007 Itineraries as versions](adr/0007-itineraries-as-versions.md) · [0008 Single user role](adr/0008-single-user-role.md) · [0009 Own server behind Caddy](adr/0009-own-server-behind-caddy.md) · [0010 Gemma 4 E4B on our server](adr/0010-gemma-on-llama-server.md) · [0011 Manual deploys](adr/0011-manual-deploys.md) · [0012 Deploy on every push](adr/0012-deploy-on-every-push.md)

**Design:** [Itinerary streaming](design/itinerary-streaming.md)

**Runbooks:** [Deploy](runbooks/deploy.md)

## For the report

The report needs one architecture diagram and three design decisions with the rejected alternative. The diagram is in the README. The three decisions are ADR-0004 (auth: an HttpOnly cookie, not `localStorage`), ADR-0006 (streaming: save on completion, not a status column) and ADR-0010 (the model on our server, not Groq, backed by the benchmark). ADR-0010 also leads into the latency and cost section.

## Lifecycle of a feature

1. **Idea** → a line under *Later* in `roadmap.md`.
2. **Larger feature** → a PRD in `prd/` (copy `prd/0000-template.md`). Small changes skip this.
3. **Started** → it moves to *Now* in `roadmap.md`, with the next step.
4. **A hard-to-reverse technical choice along the way** → an ADR in `adr/` (copy `adr/0000-template.md`).
5. **Shipped** → an entry in `CHANGELOG.md`, and the item leaves `roadmap.md`.

## Rules

- ADRs are never edited after they're accepted, except for their status line. A changed decision gets a new ADR that supersedes the old one. The one exception is the library list in [ADR-0002](adr/0002-stack.md), which that ADR says to keep current.
- Number files in order: `0001-short-title.md`.
- If a document no longer matches the code, fix it or delete it. A stale document is worse than none.
