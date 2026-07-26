# Card Authoring Policy

MemRepo cards are written for mobile review first. A card should usually fit on one phone screen after the answer is revealed.

## Three Principles

Use these principles for every card:

- Atomic: one card should test one small knowledge point. Large answers reduce review efficiency; split them into smaller cards.
- Structured: small cards can become fragmented, so every card should keep a visible place in the larger structure through deck/chapter placement, references, card links, or a brief context label.
- Polished: cards should be visually pleasant when that helps review. Use consistent Markji-native styling and "Memorize/Maimemo-like" colors, but never let decoration reduce clarity.

## Markji Syntax

Do not assume Markdown is supported by Markji card rendering. Prefer native Markji syntax:

- Q/A reveal: put the question first, then a standalone `---`, then the answer.
- Styled text: use native `[T#...#text]` syntax.
- Cloze/fill cards: use native fill syntax when appropriate.
- Multiple choice: use native `[Choice#...]` syntax when appropriate.

If Markdown code fences are not supported, do not use triple backticks. Use a short `代码例子：` label and style each code line with a light gray background:

```text
[T#,!!f3f4f6#static const int n = 1;]
[T#,!!f3f4f6#extern int g;]
```

## Size and Splitting

- One card should test one core idea.
- Keep each card short enough for comfortable mobile review.
- If the answer has several independent points, split it into multiple cards.
- If the answer needs a table, convert it to a short list or split it.
- If the code example is longer than about 6 short lines, split the card or keep only the decisive lines.

## Structure and Visual Style

- Put cards under the correct chapter so the review item has a structural home.
- Add a short context label only when it helps orientation.
- Use references or card links to connect related cards instead of merging many ideas into one card.
- Prefer a consistent restrained palette: gray hints, light gray code backgrounds, and limited accent colors.
- Avoid visual noise, excessive color, and long decorative labels.

## References

Add references only when they improve trust or follow-up study. Prefer:

- Official documentation.
- Language references or standards-adjacent references.
- High-quality maintained articles.

Do not cite random blog posts when an official reference exists.
