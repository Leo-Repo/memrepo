# Release Notes

## v1.00.01

This version is an early local-Agent proof of concept.

What works:

- Local Agent/CLI workflow for Markji memory-card creation and updates.
- Markji OpenAPI authentication check, deck/chapter inspection, card creation, and card update.
- Card authoring rules for atomic, structured, polished mobile-first cards.
- Privacy scanning for public release files.
- Example public skill and private overlay template.

What does not work yet:

- The full Gateway architecture is not implemented.
- Doubao/web Agent does not yet call a hosted MemRepo Gateway.
- OAuth Route 2 production authorization and refresh flow is not implemented.
- Feishu document publishing/sync is not connected successfully yet.

Target architecture:

```text
Doubao / Web Agent / Skill
        ↓
MemRepo Gateway
        ↓
Markji / MaiMemo Memory Card API
        ↓
Feishu Document API
```

Release safety:

- Do not commit `.env`, `memrepo.private.yaml`, `exports/`, logs, caches, or real credentials.
- Run the public-file privacy scan before publishing.
