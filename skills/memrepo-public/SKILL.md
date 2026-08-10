---
name: memrepo-public
description: Use when turning public learning material into Markji/MaiMemo memory cards, batch-import text, or safe Agent action plans while protecting private tokens, accounts, and knowledge-base content. CANONICAL authoring-policy skill for the memrepo domain — extend this skill, don't fork it (see productivity/memory-card-workflows for operations).
---

# MemRepo Public Skill

Use this skill to convert public or explicitly authorized learning material into memory-card drafts and Markji batch-import content. This public skill must not contain personal API tokens, account names, private knowledge-base URLs, private card content, or private rules.

## Operating Rules

- Treat input as public only when the user says it is public or explicitly authorizes it for this task.
- Never ask the user to paste API tokens into the conversation. Refer to private variables by name, such as `${MAIMEMO_TOKEN}`.
- If material contains personal identifiers, account data, private URLs, or secrets, stop and ask for a sanitized source or explicit permission to transform a redacted version.
- Prefer draft, lint, preview, then apply. Remote writes require an explicit action object with `confirm_apply=true`.
- If the official API cannot safely create a card, produce Markji batch-import text or CSV instead.
- Feishu knowledge-space or document creation is allowed only when the user explicitly requests it.
- Feishu deletion is dangerous. Prefer archive, move, merge, or mark deprecated; delete only with exact IDs, preview, `confirm_apply=true`, and `confirm_phrase="DELETE_CONFIRMED"`.

## Card Quality

- Follow the three card-making principles: atomic, structured, polished.
- Make each card atomic: one prompt should test one idea.
- Keep each card structurally located in the deck/chapter system, and use references or card links when a small card needs broader context.
- Make cards visually pleasant with restrained Markji-native styling, but never at the cost of clarity or review speed.
- Prefer active recall over recognition-only prompts.
- **Active-recall scenario first (官方制卡指南)**: the front must show a clear
  recall scenario — never ask "why / what is X" without first showing X.
  For concept/mechanism cards, put a short code example on the front as the
  scenario (with a lead-in such as `看这段代码：`), then ask the question.
  A bare question like `emitAction 如何被设置为 DumpAST？` is NOT acceptable;
  it must be prefixed with the defining code (cl::opt + clEnumValN) and the
  usage situation (`-emit=ast`).
- **Card front format (V2.1.0, 迭代确认版)**:
  - 标题 = 核心知识点短语（一行），**不是操作指令**（勿用"看这段代码："作标题）
  - 衔接语 = 自然引导，**不带身份标签**（勿用"面试官追问："）
  - 代码**只在正面出现一次**，问题紧扣代码上下文具体提出
  - 背面**不重复**正面已有代码，直接解答；可保留背面独有的补充代码（反例、推荐写法、等价形式等）
- **SCQ 叙事式卡面（范式 V3.0.2，2026-08 全牌组迭代确认）**：
  - 概念/机制卡正面按 **背景(S) → 冲突/悖论(C) → 代码 → 问题(Q)** 叙事，
     让卡片自带认知缺口；生产版**纯叙事、不带 S/C/Q 标签**（标签仅草稿自检用）
  - **单问句规则（V3.0.2）**：正面**只能有一个问句行**（末尾 Q）；S/C 必须用陈述句，
     不得以问句开头或穿插问句（否则首问突兀、末问重复）
  - 冲突是卡片的"钩子"：陷阱、反直觉点或常见误区；问题必须紧扣代码与冲突提出
  - 排版：S→C→代码→Q 段间**不留空行**，叙事连续成段（仅标题后、问题前保留空行分隔）
  - 背面直接解答：先结论链再要点，不重复正面代码
  - 详见 `docs/card-authoring-policy.md` SCQ Narrative Card Face 一节
- **Vary question formats by knowledge type**: concept/mechanism → Q/A with
  scenario code on the front; concrete value/API name/keyword → cloze (挖空);
  easily-confused items → multiple choice with meaningful, non-overlapping
  distractors; structure/flow/diagram → image with mask. Do not default to
  Q/A only.
- Keep deck format consistent: do not mix choice/cloze/Q&A cards back to back
  unless the knowledge type demands it.
- Keep front text short and unambiguous.
- Keep back text complete enough to self-grade.
- Keep each card short enough for comfortable mobile review, preferably one phone screen after the answer is revealed.
- If a topic has several independent points, split it into multiple cards instead of making one dense card.
- For programming cards, include a minimal code example or counterexample unless the card is purely conceptual.
- For Markji Q/A cards through the OpenAPI, use the stable separator format `question\n---\nanswer`. Do not rely on literal `Q:`/`A:` labels or inline `[Q##...]` text for card faces.
- Do not assume Markdown is supported. Prefer native Markji syntax such as `---`, `[T#...#text]`, `[F#...]`, and `[Choice#...]`.
- For code examples on mobile, keep lines short and avoid wide one-line snippets. If code blocks are unsupported, style each short code line with light gray background, for example `[T#,!!f3f4f6#static const int n = 1;]`.
- Use cloze cards only when the hidden term is the thing to remember.
- Use multiple-choice cards only when distractors are meaningful and non-overlapping.
- Add references only when useful, usually at the end of the answer. Prefer official docs, official references, standards-adjacent references, or high-quality maintained articles.
- **面试相关点必须对标高质量题库**：卡片内容凡涉及面试考点/问法，优先参考
  `references/interview-question-sources.md`（剑指 Offer、LeetCode/力扣、CodeTop、
  牛客真题、百面机器学习、深度学习500问、LLM 面试仓库、awesome-compilers、
  BBuf/tvm_mlir_learn 等，含编译器/AI 编译器方向）。问法对标题库，答案内容以官方文档/教材为准。
- Include source title for traceability; avoid storing private source URLs unless the private overlay authorizes it.

## Deck Structure

- Treat each deck as a knowledge base, course, or book.
- Automatically design a reasonable chapter structure from the actual material. Prefer official documentation, language references, API references, standards indexes, or user-supplied book/course tables of contents.
- Choose or propose the target chapter before creating any card. Do not put cards into `默认章节` unless no better chapter exists and the user approves that fallback.
- If the correct chapter does not exist and the API cannot create chapters, output `chapters_to_create` and stop before remote writes.
- For programming decks, prefer chapters based on official reference/manual structure. For C++, map declarations, namespaces, scope, linkage, storage duration, `extern`, `static`, `thread_local`, `mutable`, `typedef`, and `using` alias topics to `03 声明、作用域与链接` unless the private overlay says otherwise.
- See `docs/deck-structure-policy.md` for the expected chapter proposal format.
- See `docs/card-authoring-policy.md` for Markji syntax, mobile sizing, code formatting, and reference rules.

## Study Plan

- Newly created or edited Markji cards should be added to the user's memory plan.
- If a Markji study-plan API is available in the runtime toolset, call it after card creation/update and verify the card appears in review mode.
- If no study-plan API is available, clearly report that the user must add the deck/chapter to the memory plan in the Markji app or website. Do not claim automatic scheduling was completed.
- When diagnosing "answer shown immediately" on mobile, distinguish card browsing/editing from review mode: review mode requires the deck/chapter to be in the memory plan.

## Output Formats

For structured drafts, output JSON matching `schemas/card.schema.json`:

```json
{
  "cards": [
    {
      "deck": "Deck name",
      "chapter": "Chapter name",
      "card_type": "qa",
      "front": "Question",
      "back": "Answer",
      "tags": ["tag"],
      "source": { "title": "Source title" },
      "privacy_level": "public"
    }
  ]
}
```

For tool actions, output JSON matching `schemas/agent-action.schema.json`. Remote write actions must first be shown as a preview, then repeated with `confirm_apply=true` only after the user confirms.

For Feishu delete actions, also include `confirm_phrase: "DELETE_CONFIRMED"` and exact `target.space_id` or `target.node_token`.

## Workflow

1. Confirm the material is public or explicitly authorized.
2. Infer or select the target deck chapter from official docs, books, or existing coherent deck structure.
3. If needed, output a proposed chapter structure before drafting write actions.
4. Draft cards in the structured schema.
5. Remove duplicates and private details.
6. Generate Markji batch-import text or an action plan with resolved `chapter_id`.
7. Prefer dry-run preview before any API write.
