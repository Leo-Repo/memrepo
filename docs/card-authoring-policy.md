# Card Authoring Policy

MemRepo cards are written for mobile review first. A card should usually fit on one phone screen after the answer is revealed.

## Three Principles

Use these principles for every card:

- Atomic: one card should test one small knowledge point. Large answers reduce review efficiency; split them into smaller cards.
- Structured: small cards can become fragmented, so every card should keep a visible place in the larger structure through deck/chapter placement, references, card links, or a brief context label.
- Polished: cards should be visually pleasant when that helps review. Use consistent Markji-native styling and "Memorize/Maimemo-like" colors, but never let decoration reduce clarity.

## Active Recall First (官方制卡指南对齐)

The card front must present a **clear recall scenario**, not a bare question.
Per the official Markji card-making guide (墨墨记忆卡 260413 公告):

> 卡片首先展示出来的应该是需要回忆的内容……必须要有一个明确的需要回忆的场景。

**Rule: never ask "why / what is X" without first showing X.**

Bad front (bare question, no context):

```text
emitAction 如何被设置为 DumpAST？
```

Good front (scenario code + situation + question — three-part):

```text
LLVM 命令行工具中定义枚举选项：

static cl::opt<enum Action> emitAction("emit", ...);
cl::values(clEnumValN(DumpAST, "ast", "output the AST dump"));

用户执行：-emit=ast

请问 emitAction 的值会被设置成什么？为什么？
```

For a "概念/机制" card, put the code example **in the front** as the
scenario, then ask the question. The back then explains.

## Question Formats (问题形式多样化)

Pick the format that matches the knowledge point; do not default to Q/A only.

| Knowledge point | Preferred format |
|---|---|
| Concept / mechanism ("为什么", "本质") | Q/A with scenario code on the front |
| Concrete value / API name / keyword | Cloze (挖空): `[____]` in the front |
| Distinguishing easily-confused items | Multiple choice with meaningful distractors |
| Structure / flow / diagram | Image with mask (图片遮罩) |

Official guidance (260722 答疑) also recommends 文字挖空 and 图片遮罩 for
multi-point cards instead of many answer lines.

Keep the deck's format **consistent**: avoid mixing one-choice card, one
cloze card, and one Q/A card back to back unless the knowledge type demands it.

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
