# MemRepo Doubao Private Skill Overlay Example

This file is an example. Create your private copy outside the published repository or store the content in Doubao's private skill/knowledge area. Do not put real tokens here.

## Private Variables

- `MAIMEMO_TOKEN`: stored in the platform private variable manager.
- `FEISHU_ACCESS_TOKEN`: optional, stored in the platform private variable manager.
- `FEISHU_SPACE_ALLOWLIST`: a comma-separated private list of Feishu wiki space IDs the Agent may read or maintain.

## Allowed Sources

- Only read or maintain sources listed in `FEISHU_SPACE_ALLOWLIST`.
- If a user gives a source outside the allowlist, ask for confirmation and use a sanitized extract.
- Do not retain full private source text in public outputs.
- Creating a new Feishu knowledge space or document is allowed when the user asks for it and the target is clearly named.
- Deleting a Feishu knowledge space or document is disabled by default. Prefer archive, move, or mark deprecated.
- If deletion is unavoidable, require a preview, exact `space_id` or `node_token`, and the confirmation phrase `DELETE_CONFIRMED`.

## Personal Card Preferences

- Default deck: `replace-with-private-deck-name`
- Default chapter policy: group by source title, then section heading.
- Default card style: short QA cards first, cloze cards only for definitions or formulas.
- Tags: use 1 to 3 tags, lowercase when possible.
- Card-making principles: atomic, structured, polished.
- Visual style: restrained Markji-native styling, light gray code backgrounds, no noisy decoration.

## Apply Policy

- Always create a preview before writing.
- Use `confirm_apply=true` only after the user explicitly asks to apply the preview.
- If card creation is unsupported by the official API, export Markji batch-import text and tell the user where the export was generated.
- Never echo `MAIMEMO_TOKEN`, `FEISHU_ACCESS_TOKEN`, `client_secret`, or full private URLs.
