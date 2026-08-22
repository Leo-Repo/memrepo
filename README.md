# MemRepo

MemRepo helps a private web/cross-platform Agent turn public learning material into maintainable Markji memory cards, with privacy guardrails first.

## Project Goal

MemRepo is intended to solve a small but persistent learning workflow problem: capture valuable fragmented knowledge anywhere, let an AI Agent turn it into memory cards, add those cards to a memory plan, and gradually build a personal knowledge base.

Original workflow sketch (v1 手绘版):

![Workflow board](https://cdn.nlark.com/yuque/0/2026/jpeg/21623960/1784969390087-9332f4c2-a49d-4a0d-b7fd-888a0b6b2f4d.jpeg)

Current architecture (v2, implemented — 浅色版):

![MemRepo v2 Architecture](docs/memrepo-architecture-light.svg)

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

Version: `v1.2.0`

This release implements the full personal-agent workflow: capture fragmented
knowledge anywhere, let an AI Agent turn it into memory cards, sync cards into
a book-structured Feishu knowledge base, and gradually build a personal
knowledge library.

Implemented:

- Local CLI for privacy scanning, card validation, Markji card inspection, card creation, and card updates.
- **MaiMemo OIDC OAuth 2.0** (Route 2): authorization-code flow with
  `refresh_token` auto-renewal (requires `prompt=consent`), token rotation,
  concurrent-refresh safety via an flock sidecar lock, and automatic fallback
  to the legacy `MAIMEMO_TOKEN` env var.
- **Feishu knowledge-base publishing**: create / list / clear / rebuild wiki
  documents, markdown -> docx block conversion, and an `upsert` flow that
  rebuilds a document in place (整篇重建).
- **`memrepo sync`**: fetch a Markji deck (optionally one chapter), render a
  book-style Markdown document, and publish/rebuild it in a Feishu wiki space.
- Public Agent skill and private overlay template.
- Mobile-first Markji card authoring rules: atomic, structured, polished
  (SCQ narrative paradigm, currently V3.0.x).
- **墨墨背单词 vocabulary (记单词) workflow**: a `memo`-domain client
  (`src/memrepo/vocabulary.py`) that manages word-books (词本), vocabulary, and
  word cards (释义/助记/例句), plus the 记单词 card paradigm
  (`docs/vocabulary-card-policy.md`, V1.0.0). Requires the additional
  `open.memo.content` scope.
- C++ deck experiment using Markji API (50 cards across 3 chapters).

Not implemented yet (out of scope for single-user use):

- Multi-user token management / per-user authorization.
- Full MemRepo Gateway HTTP service (the local CLI + Agent skill covers the
  single-user workflow).
- Markji review/study-data API is not exposed by the open platform yet (the
  vocabulary `study/*` endpoints also returned 404 as of 2026-08); the
  review-feedback loop relies on the user telling the Agent which cards need
  reinforcement.

Target architecture (single-user, implemented):

```text
Hermes / Doubao / Web Agent + Skill
        ↓
memrepo CLI (oidc.py · maimemo.py · vocabulary.py · sync.py · feishu.py)
        ↓
Markji / MaiMemo Memory Card API  ──┐
        └── 复习反馈（手动）          │
                                   ↓
                          Feishu Wiki 书结构（整篇重建）
```

This repository is safe to publish by design:

- Public Agent skill template: `skills/memrepo-public/SKILL.md`
- Private Agent overlay example: `private-templates/doubao-private-skill.example.md`
- API application guide: `docs/api-application.md`
- Doubao private Agent guide: `docs/doubao-private-agent.md`
- Card authoring policy: `docs/card-authoring-policy.md`
- Vocabulary (记单词) card paradigm: `docs/vocabulary-card-policy.md`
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
       MAIMEMO_SCOPES="openid profile open.markji.content open.memo.content offline_access"
python -m memrepo maimemo oidc-auth-url        # open the printed URL, authorize
python -m memrepo maimemo oidc-exchange <CODE> # exchange the code for tokens
python -m memrepo maimemo oidc-status          # verify tokens are healthy
python -m memrepo maimemo list-decks           # API calls use the OIDC token automatically
```

The OIDC access token refreshes automatically near expiry via the stored
`refresh_token` (requires `prompt=consent` at authorization time — the CLI adds
it for you). See `docs/api-application.md` for full details and known pitfalls.

**Sync a deck (or one chapter) into a Feishu wiki document:**

```bash
export FEISHU_SPACE_ALLOWLIST="space-id" FEISHU_APP_ID="..." FEISHU_APP_SECRET="..."
python -m memrepo sync --deck "C++" --space-id <space-id> --title "第 1 章 声明与类型基础"
python -m memrepo sync --deck "C++" --chapter "名称空间" --space-id <space-id> --title "..." --output ch.md
```

The sync command rebuilds the target document in place (整篇重建): existing
document with the same title is cleared and rewritten, otherwise a new wiki
node is created. Chapter grouping is done by the Markji chapter the cards
belong to.

**Add a vocabulary word (记单词) to a word-book:**

```python
from memrepo import vocabulary

vocabulary.add_word(
    "mnemonic",
    interpretation="n. 助记符，记忆术；adj. 助记的，记忆的",
    note="源自希腊记忆女神 Mnemosyne，首字母 m 不发音，与 memory 同源",
    note_type="词源",
    phrase="A mnemonic is a device that helps you remember something.",
    phrase_interpretation="助记符是一种帮你记忆的工具。",
    notepad_id="<word-book id>",
    chapter="学习",
)
```

This requires the `open.memo.content` scope (see the OIDC scopes above). The
card paradigm is documented in `docs/vocabulary-card-policy.md` (V1.0.0).

The repository intentionally excludes `.env`, `memrepo.private.yaml`, `exports/`, logs, caches, and any real API credentials.
