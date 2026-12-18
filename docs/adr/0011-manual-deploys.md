# ADR-0011: Deploy by hand, not on every push

- **Status:** Accepted. Supersedes the deploy trigger in [ADR-0009](0009-own-server-behind-caddy.md). Deploy trigger superseded by [ADR-0012](0012-deploy-on-every-push.md); the server owner's access stays accepted
- **Date:** 2026-12-18

## Context

[ADR-0009](0009-own-server-behind-caddy.md) had GitHub Actions deploy every push to `main` once the tests pass. Not every group member has access to the server, and we don't plan to give it to them (seems harsh but the server is not ours, and if something brokes I (Nicolás) am held responsible for it). With deploys on push, any push to `main`, including one by mistake, changes the live app. We want a deploy to happen only when someone means it.

The server belongs to someone outside the group, not to a group member as ADR-0009 says. Its owner has root, so they can read `/etc/travel-assistant.env` (the Neon string and `JWT_SECRET`), the code and the data the app handles. Nothing on the server can prevent that.

## Decision

CI only runs the tests. A separate `Deploy` workflow starts only by hand: `gh workflow run deploy.yml`, or *Actions → Deploy → Run workflow*. It runs the tests, then deploys, and only from `main`.

We accept the server owner's access as a known risk and trust them the way we would trust a cloud host.

## Alternatives considered

- **Manual deploys that also wait for the repo owner's approval** (a GitHub environment with a required reviewer): stops other members from deploying on purpose too, but adds a click to every deploy. Accidental deploys are the problem, not members deploying.
- **Deploy on version tags:** a clear record of what was live, but more ceremony than one command.
- **A least-privilege Neon role for the app, with migrations run from CI:** the credential on the server couldn't change the schema, but the server's owner could still read and change user data. Not worth the extra setup now.
- **Hosting where nobody outside the group has root:** reopens ADR-0009 and the model on our server ([ADR-0010](0010-gemma-on-llama-server.md)).

## Consequences

- Merged work isn't live until someone runs Deploy. The demo has to be deployed on purpose before the defence.
- Any member with write access to the repo can deploy, without server access.
- The deploy runs `deploy/deploy.sh`, which pulls `main` as it is at that moment. A push between the tests and the deploy step would ship untested; CI on that push still tests it.
- The server's owner can read the database string and every user's data. If that changes, the database password and `JWT_SECRET` have to be rotated.
