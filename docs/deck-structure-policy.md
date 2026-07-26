# Deck Structure Policy

Each Markji deck should be treated as a knowledge base, course, or book. Cards must be created under the chapter that best matches the topic.

## Agent Responsibility

The Agent should automatically design a reasonable chapter structure from the actual material and its domain. Do not ask the user to manually invent chapters when the source itself gives enough structure.

Use this priority order:

1. Official documentation structure, language reference, API reference, or standards index.
2. A well-known textbook or course table of contents supplied by the user.
3. The existing deck chapter structure, if it is already coherent.
4. A concise domain taxonomy inferred from the material.

## Placement Rules

- Choose or propose a chapter before drafting write actions.
- Prefer stable concept chapters over one-off note titles.
- Keep chapter names short, ordered, and reusable.
- Put prerequisite/foundation cards before advanced cards.
- Do not put cards in `默认章节` unless no better chapter exists and the user approves that fallback.
- If the right chapter does not exist and the API cannot create chapters, output a `chapters_to_create` list and stop before writing, or create an import package for manual chapter setup.

## Chapter Proposal Format

When a deck needs structure, output:

```json
{
  "deck": "Deck name",
  "chapters_to_create": [
    "01 Foundation",
    "02 Core Concepts",
    "03 Advanced Topics"
  ],
  "card_placements": [
    {
      "card_front": "Question text",
      "target_chapter": "02 Core Concepts",
      "reason": "Matches the official reference section about this concept."
    }
  ]
}
```

Remote write actions must include the resolved `chapter_id`. If the `chapter_id` is unknown, do not write the card.
