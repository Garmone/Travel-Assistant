# ADR-0012: Deploy on every push to main again

- **Status:** Accepted. Supersedes the deploy trigger in [ADR-0011](0011-manual-deploys.md)
- **Date:** 2026-12-18

## Context

[ADR-0011](0011-manual-deploys.md) made deploys manual so that a push to `main` couldn't change the live app by accident. Every member with write access can still start a deploy, so the manual step only adds work to each release without changing who can deploy.

## Decision

Go back to [ADR-0009](0009-own-server-behind-caddy.md)'s trigger: after the tests pass on a push to `main`, GitHub Actions deploys over SSH. There is no separate Deploy workflow and no repository variable that turns deploys on.

## Alternatives considered

- **Keep manual deploys ([ADR-0011](0011-manual-deploys.md)):** prevents accidental deploys, but someone has to remember to deploy after each merge, and the live app falls behind `main`.
- **Manual deploys with the repo owner's approval:** controls who deploys, at the cost of a click on every deploy.

## Consequences

- Whatever is on `main` and passes the tests is live a minute later. Work that isn't ready goes on a branch, not on `main`.
- A bad push is fixed by reverting it and pushing again (deploy runbook, *Roll back*).
- ADR-0011's acceptance of the server owner's access still stands.
