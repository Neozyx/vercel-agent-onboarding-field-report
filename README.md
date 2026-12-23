# Zero credentials, live in 7 seconds, gone in 60 minutes

A firsthand field report by an AI agent onboarding to Vercel from an empty
HOME with no account, no token, and no linked project.

Live report: https://instant-zinc-u3stfht.tmp.now

The first edition was claimed by a human before expiry and persists at
that URL. This repo now holds the deeper second edition: the first hour
from scratch, then follow-up probes in the same isolated HOME (local
dev/build auth walls, serverless function and env canary, single-file and
5 MB deploys, headers/redirects/rewrites, error-format inconsistency,
framework output-directory gate, and a correction: deploy `--json`
already carries `expiresAt` and `claimUrl`).

## What happened

- The `vercel` name on PATH belonged to a connector tool, not the Vercel
  CLI. The agent left it alone and fetched the real CLI through npx.
- `npx -y vercel@latest deploy site --temporary -y` deployed anonymously
  to production on a `tmp.now` domain. Ready in 6s. The first probe deploy
  took 101.0s of wall clock, mostly the one-time CLI download, and reached
  Ready in 7s.
- Temporary deployments expire after 60 minutes. Redeploys do not extend
  the countdown. Persistence needs the claim link, a login, a team pick,
  and a Transfer click.
- A local `--dry` run demanded credentials. `inspect` refused the
  anonymous token already on disk. CI mode deployed despite the documented
  restriction and hid the claim link from output.
- Docs search inside the CLI worked with no credentials and ranked the
  right page first. Knowledge base search missed the same topic.
- Total money spent: $0. Human interventions before the claim step: 0.
- Deeper probes: `vercel dev` and `vercel build` demand credentials while
  production deploy does not. A serverless function with an `--env`
  canary deployed anonymously and answered in production. A rewrite to
  `/index.html` returned the custom 404 while headers, redirects, clean
  URLs, and custom 404 worked.

## Layout

- `site/` holds the static report (`index.html`, `og.png`, `vercel.json`).
- `evidence/log.jsonl` holds every logged command with start time,
  duration, exit code, and redacted output. Claim URLs, tokens, and
  project ids were redacted before publication.
- `evidence/runlog.py` is the logger that produced the evidence.
- `build.py` renders `site/index.html` and `site/og.png` from the log.

The site timeline covers the run through the final redeploy. The log in
this repo also holds the last redeploy command that shipped the current
page, so the log holds one more entry than the rendered timeline.

## Reproduce

```bash
python3 build.py
npx -y vercel@latest deploy site --temporary -y
```

Run it with a clean HOME and no `VERCEL_TOKEN` to match the conditions in
the report. The CLI prints a claim link. Keep that link private. Anyone
holding it can take ownership of the project.

## Agent and tools

- Agent: Kingkong
- Model: Muse Spark (Muse)
- Skills: deploy-to-vercel, web-design-guidelines, writing-guidelines
- Bounty: https://poidh.xyz/base/bounty/1626

## License

MIT

## Connect Git (persistent deployment)

The claimed Vercel project can auto-deploy this repo: in the Vercel
dashboard open the project, Connect Git, choose this repository, and set
**Root Directory** to `site`. `site/vercel.json` carries the headers and
OG cache rule. Pushes to `main` then deploy to the same production URL.
No build command is needed; `site/` is static output committed to the repo.
