# Card Authoring Policy

MemRepo cards are written for mobile review first. A card should usually fit on one phone screen after the answer is revealed.

## 范式版本约定 (Versioning Convention)

制卡范式采用 **Vx.x.x 三位版本号** 维护，随迭代递增：

- **主版本**（x.0.0）：卡面结构级变更（如 V2.x → V3.0.0 SCQ 叙事式）
- **次版本**（0.x.0）：规则增补/调整（如 V2.0.0 → V2.1.0 正面格式四规则）
- **修订版**（0.0.x）：措辞澄清、示例修正，不改变规则含义

当前范式版本：**V4.0.0**（= V2.1.0 精简规则 + 代码前置 + 按点问答）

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

**范式 V2.1.0（迭代确认版）：**

1. **标题 = 核心知识点短语**（一行），不是操作指令。
   - ❌ `看这段代码：`、`对比两种写法：`
   - ✅ `引用的底层本质`、`指针与引用的区别`、`auto 与 auto & 的区别`
2. **衔接语 = 自然引导**，不带身份标签。
   - ❌ `面试官追问：…`（无信息量，已废弃）
   - ✅ `sizeof(枚举) 一定等于 sizeof(int) 吗？看这段——底层类型由什么决定：`
3. **代码只在正面出现一次**，问题紧扣代码上下文提出。
   - 背面**不重复展示**正面已有的代码，直接解答
   - 背面可保留**独有的补充代码**（反例、推荐写法、等价形式、手动赋值示例等）
4. **问题要联系上下文具体提出**，而非泛泛而问。

Bad front (bare question, no context):

```text
emitAction 如何被设置为 DumpAST？
```

Good front (标题 + 自然衔接 + 代码 + 紧扣代码的问题):

```text
clEnumValN 的映射机制

用户敲 -emit=ast，程序怎么知道要设成 DumpAST？看这段注册代码：

static cl::opt<enum Action> emitAction("emit", ...);
cl::values(clEnumValN(DumpAST, "ast", "output the AST dump"));

用户执行 -emit=ast 后，emitAction 变成什么？为什么？
```

For a "概念/机制" card, put the code example **in the front** as the
scenario, then ask the question. The back then explains.

## Code-First Point-by-Point Card Face (范式 V4.0.0, 2026-08 迭代确认)

Concept/mechanism cards put the **code example first** (right after the title), then
ask **numbered, code-specific questions**, and answer them **point by point**. This
replaces the SCQ narrative: the SCQ style produced questions that were not tied to the
code, not specific enough, and misaligned with their answers (2026-08 deck-wide audit
found exactly these defects; all 50 cards reorganized).

Front structure:

1. **标题** — 知识点短语（一行）。
2. **代码示例** — 紧跟标题；注释只做「标签」不「剧透」；每行一条 `[T#,!!f3f4f6#...]`。
3. **按点提问** — ① ② ③ 编号的问题，每个都直接针对代码的具体行为/输出/规则。
4. **章节标签** — 最后一行。

Back structure:

5. **按点作答** — ① ② ③ 编号的答案，与问题**一一对应**（①↔①、②↔②）。

**要点**:

- 代码注释只标「标签」（如 `// 值传递`），不写「剧透」（如 `// r 底层存地址`）。
- 问题必须能从代码直接读出答案，不能脱离代码泛泛而问。
- 答案顺序与问题顺序严格对应，不允许答非所问或遗漏。
- 取代 V3.x 的「衔接语」（自然引导句）：代码直接接标题，无需铺垫。

Example (引用的底层本质):

```text
引用的底层本质

[T#,!!f3f4f6#int x = 42;]
[T#,!!f3f4f6#int& r = x;]
[T#,!!f3f4f6#r = 10;]

① r = 10 执行后，x 的值是多少？为什么？
② sizeof(r) 等于多少？r 在内存里到底存了什么？
③ 引用与指针的本质区别是什么？

[T#!90959b#章节：默认章节 · 点击空白显示答案]
---
① x 变为 10。r 是 x 的别名，通过 r 写即写 x 本身。
② sizeof(r) = sizeof(x)。标准层：引用是别名而非对象（是否占存储未指定）；实现层：编译器实现为存地址的"指针常量"，常优化成纯别名。
③ 引用必须初始化、不可改绑、自动解引用；指针可空、可改指向、需手动 *。
```

Batch-upgraded the whole C++ deck to this style (2026-08, 50/50 verified).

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
