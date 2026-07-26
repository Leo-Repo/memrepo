# Security and Release Checklist

MemRepo's release rule is simple: public artifacts must not contain personal APIs or private knowledge.

## Never Commit

- `.env` or real runtime config.
- `MAIMEMO_TOKEN`, `FEISHU_ACCESS_TOKEN`, `client_secret`, access tokens, refresh tokens, or Bearer headers.
- Private Feishu, Markji, note-app, or account URLs.
- Real account identifiers, phone numbers, emails, legal names, screenshots with tokens, logs, caches, and exported private content.
- Private Agent overlays that contain personal deck names, private allowlists, or personal workflow notes.

## Allowed in Public Repo

- `.example` files with placeholders.
- Public skill instructions.
- Public documentation links.
- Public sample cards with invented content.
- Schema and validation code.

## Release Commands

```bash
python -m memrepo privacy scan --release .
python -m memrepo cards validate examples/cards.sample.json
python -m memrepo maimemo apply examples/actions.sample.json --dry-run
git status --short
```

The release scan must pass before publishing. If it reports a finding, remove or redact the source file before continuing.

## Runtime Boundaries

- API tokens live in platform private variables or server environment variables.
- The Agent may refer to variable names but must never print values.
- Logs should contain action summaries, not full source text.
- Source references should use a title and hash when possible.
- Remote writes require preview and `confirm_apply=true`.
- Feishu space/document creation is allowed only after the target is named and shown in preview.
- Feishu space/document deletion is disabled by default. Prefer archive or move; require exact IDs and `DELETE_CONFIRMED` before any delete action.
