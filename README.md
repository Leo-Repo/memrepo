# MemRepo

MemRepo helps a private web/cross-platform Agent turn public learning material into maintainable Markji memory cards, with privacy guardrails first.

## Project Goal

MemRepo is intended to solve a small but persistent learning workflow problem: capture valuable fragmented knowledge anywhere, let an AI Agent turn it into memory cards, add those cards to a memory plan, and gradually build a personal knowledge base.

Original workflow sketch:

![Workflow board](https://cdn.nlark.com/yuque/0/2026/jpeg/21623960/1784969390087-9332f4c2-a49d-4a0d-b7fd-888a0b6b2f4d.jpeg)

Required capabilities:

- Markji/MaiMemo memory-card deck creation and management.
- Structured knowledge-base organization, with Feishu as the first example target.
- A distributable skill that different Agents can load across platforms and projects.

Core constraints:

- Privacy first: only read or edit public or explicitly authorized knowledge bases.
- Never leak private information, including API keys, real names, account IDs, tokens, private URLs, logs, or exported private content.
- Preserve document version history. Do not delete documents as a default operation; prefer move, add, merge, archive, or mark deprecated.

Reference documents:

- Feishu Wiki API: https://open.feishu.cn/document/server-docs/docs/wiki-v2/wiki-overview
- MaiMemo / Markji OpenAPI: https://open.maimemo.com/
- Markji card syntax discussion: https://markji.discourse.group/t/topic/662

## Current Release

Version: `v1.00.01`

This release only proves the local Agent workflow for creating and maintaining Markji/MaiMemo memory cards through the Markji OpenAPI.

Implemented:

- Local CLI for privacy scanning, card validation, Markji card inspection, card creation, and card updates.
- Public Agent skill and private overlay template.
- Mobile-first Markji card authoring rules: atomic, structured, polished.
- C++ deck experiment using Markji API.

Not implemented yet:

- Full MemRepo Gateway service.
- Doubao/web Agent calling a hosted Gateway.
- OAuth Route 2 production token management.
- Feishu document publishing/sync. The Feishu service has not connected successfully yet.

Target architecture, not completed in this version:

```text
Doubao / Web Agent / Skill
        ↓
MemRepo Gateway
        ↓
Markji / MaiMemo Memory Card API
        ↓
Feishu Document API
```

This repository is safe to publish by design:

- Public Agent skill template: `skills/memrepo-public/SKILL.md`
- Private Agent overlay example: `private-templates/doubao-private-skill.example.md`
- API application guide: `docs/api-application.md`
- Doubao private Agent guide: `docs/doubao-private-agent.md`
- Card authoring policy: `docs/card-authoring-policy.md`
- Deck structure policy: `docs/deck-structure-policy.md`
- Release privacy checklist: `docs/security-and-release.md`
- Python CLI: `python -m memrepo`

Do not commit real API tokens, account identifiers, private knowledge-base URLs, exported private content, logs, or local config.

## Quick Start

```bash
python -m memrepo privacy scan --release README.md docs skills schemas src tests examples private-templates .env.example memrepo.config.example.yaml pyproject.toml
python -m memrepo cards validate examples/cards.sample.json
python -m memrepo cards export examples/cards.sample.json --format markji
python -m memrepo maimemo apply examples/actions.sample.json --dry-run
```

To execute Markji/MaiMemo actions, configure credentials outside the repo.

**Route 1 — personal runtime token (quick validation):**

```bash
export MAIMEMO_TOKEN="replace-with-your-runtime-token"
python -m memrepo maimemo apply examples/actions.sample.json --execute
```

**Route 2 — OIDC application (preferred, long-lived):** after your open-platform
application is approved, configure the client credentials and run the
authorization flow once:

```bash
export MAIMEMO_CLIENT_ID="..." MAIMEMO_CLIENT_SECRET="..." \
       MAIMEMO_REDIRECT_URI="https://your-domain" \
       MAIMEMO_SCOPES="openid profile open.markji.content offline_access"
python -m memrepo maimemo oidc-auth-url        # open the printed URL, authorize
python -m memrepo maimemo oidc-exchange <CODE> # exchange the code for tokens
python -m memrepo maimemo oidc-status          # verify tokens are healthy
python -m memrepo maimemo list-decks           # API calls use the OIDC token automatically
```

The OIDC access token refreshes automatically near expiry via the stored
`refresh_token` (requires `prompt=consent` at authorization time — the CLI adds
it for you). See `docs/api-application.md` for full details and known pitfalls.

The repository intentionally excludes `.env`, `memrepo.private.yaml`, `exports/`, logs, caches, and any real API credentials.
