# Card Authoring Policy

MemRepo cards are written for mobile review first. A card should usually fit on one phone screen after the answer is revealed.

## 范式版本约定 (Versioning Convention)

制卡范式采用 **Vx.x.x 三位版本号** 维护，随迭代递增：

- **主版本**（x.0.0）：卡面结构级变更（如 V2.x → V3.0.0 SCQ 叙事式）
- **次版本**（0.x.0）：规则增补/调整（如 V2.0.0 → V2.1.0 正面格式四规则）
- **修订版**（0.0.x）：措辞澄清、示例修正，不改变规则含义

当前范式版本：**V3.0.2**（= V2.1.0 + SCQ 叙事式卡面 + 段落连续排版规则 + 单问句规则）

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

## SCQ Narrative Card Face (范式 V3.0.0, 2026-08 迭代确认)

Concept/mechanism cards use an **SCQ narrative** — 背景 → 冲突 → 问题 — instead of
flat exposition, so the card carries its own cognitive gap. Production cards are
**pure narrative, no S/C/Q labels** (labels are only for the drafting stage / self-check).

Front structure:

1. **S — 背景铺垫**: one line setting the scene (what this is for: scenario, use case, premise).
2. **C — 冲突/悖论**: the trap, counter-intuitive point, or common mistake — the card's hook.
3. **代码场景**: shown right after the conflict (appears ONCE on the front).
4. **Q — 核心问题**: tied to the code and the conflict.

Back structure:

5. **A — 直接解答**: conclusion chain first, then bullet points; do NOT repeat front code.

**排版规则（V3.0.1 修订）**: S → C → 代码 → Q 段间**不留空行**，叙事连续成段；
仅「标题后」与「问题前」保留空行作为视觉分隔。代码行紧接 C 的冒号、Q 紧接代码，
保证一屏内行文连贯。

**单问句规则（V3.0.2 修订）**: 正面**只能有一个问句行**——即末尾的 Q。
S（背景）与 C（冲突/悖论）必须用**陈述句**描述情境与反差，不得以问句开头或穿插问句；
否则会出现"首问无代码依托、末问与首问重复"的语义不连贯（2026-08 批量审计 50 张卡发现 38 张此类问题，已全量修复）。
QA 校验：正面问句行数必须 = 1。

Example (拷贝构造参数为什么必须是引用):

```text
拷贝构造参数为什么必须是引用

拷贝构造函数负责"复制一份"——传参、返回、A b = a; 都靠它。

但它自己的参数若按值传递，就陷入悖论——拷贝它，又需要拷贝构造：

MyClass(const MyClass& o); // ✓ 正确
MyClass(MyClass o);        // ✗ 无限递归

为什么按值传参必然无限递归？const T& 规避了什么？
---
值传递本身就调用拷贝构造 → 参数又要按值传 → 再调拷贝构造……
无限递归，直接栈溢出。

const T& 一次解决两个问题：
- 只传地址，不触发拷贝，递归链被切断
- const 保证不修改原对象，且能绑定右值
```

Batch-upgraded the whole C++ deck to this style (2026-08, 45/45 verified).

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
