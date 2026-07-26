# Doubao Private Agent Guide

This project is designed for a Doubao-first private Agent workflow. Public files teach the Agent how to work; private variables give it runtime access without exposing secrets.

## Setup

1. Add the public skill content from `skills/memrepo-public/SKILL.md`.
2. Create a private overlay from `private-templates/doubao-private-skill.example.md`.
3. Store secrets in Doubao or your platform's private variable manager:
   - `MAIMEMO_TOKEN`
   - `FEISHU_ACCESS_TOKEN`
   - `FEISHU_SPACE_ALLOWLIST`
4. Keep the real overlay outside git, or name it something ignored such as `memrepo.private.yaml`.
5. Use `memrepo.config.example.yaml` only as a shape reference; the real config belongs in private storage.

## OAuth + Gateway Mode

For long-running use, prefer a MemRepo Gateway instead of giving Doubao raw tokens.

The Gateway owns:

- MaiMemo OAuth callback and token exchange.
- MaiMemo OpenAPI calls.
- Feishu OpenAPI calls.
- Privacy scans and write previews.

Doubao owns:

- Understanding the source material.
- Drafting atomic, structured, polished cards.
- Asking the Gateway to preview or apply approved actions.

Recommended endpoints:

```text
https://memrepo.example.com/auth/maimemo/login
https://memrepo.example.com/auth/maimemo/callback
https://memrepo.example.com/agent/maimemo/actions
https://memrepo.example.com/agent/feishu/sync
```

Doubao should call the Gateway with task data and action JSON. It should not receive `client_secret`, refresh tokens, or raw long-lived access tokens.

## Agent Workflow

Ask the Agent to follow this sequence:

1. Collect only public or explicitly authorized material.
2. Infer a chapter structure from official docs, a book/course table of contents, or the existing deck.
3. If the correct chapter is missing, output `chapters_to_create` and pause before writing.
4. Draft cards as JSON matching `schemas/card.schema.json`, following atomic, structured, polished card-making principles.
5. Select the target deck chapter from the private chapter map or official-reference structure.
6. Run or request `memrepo cards validate`.
7. Produce a preview and explain what will change, including the target chapter and whether any long content was split.
8. Create Feishu spaces or documents only when the user explicitly requests it and the target name is clear.
9. Prefer archive, move, merge, or mark deprecated over deleting Feishu spaces or documents.
10. If deletion is unavoidable, require exact IDs, preview, and confirmation phrase `DELETE_CONFIRMED`.
11. If Markji API creation is unsupported, export Markji batch-import text or CSV.
12. If API update is supported and the user confirms, emit an action plan matching `schemas/agent-action.schema.json` with `confirm_apply=true`.
13. After writing Markji cards, add them to the memory plan if a supported API/tool exists; otherwise tell the user to add the deck/chapter to the plan in Markji UI.

## Prompt Starter

```text
Use the MemRepo public skill and my private overlay.
Turn the authorized source below into Markji memory cards.
Do not reveal or ask me to paste API tokens.
First output card JSON and a write preview.
Design or select the chapter automatically from official docs/book structure before writing.
Only emit confirm_apply=true after I explicitly approve the preview.
```

## Safe Failure Modes

- Missing token: ask the user to configure the platform private variable.
- Expired token: ask for reauthorization.
- Unsupported create-card API: export batch-import text.
- Source outside allowlist: ask for an authorized sanitized extract.
- Privacy scan finding: stop and show only the finding category and file location.
- Feishu deletion request: refuse until exact `space_id` or `node_token`, preview, and `DELETE_CONFIRMED` are present.
- Missing Markji chapter: output `chapters_to_create` and ask the user to create the chapter in Markji UI, unless a tool for chapter creation is available.
- Missing study-plan API: report the limitation and ask the user to add the deck/chapter to the Markji memory plan manually.
- Long card: split into multiple mobile-sized cards before writing.
- Unsupported Markdown/code fences: use native Markji formatting and light gray `[T#,!!f3f4f6#...]` code lines.
- Fragmented card: add chapter placement, source reference, or a card link rather than merging many ideas into one card.
