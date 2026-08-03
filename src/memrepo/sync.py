"""Sync Markji decks to a Feishu knowledge base as book-structured documents.

Pipeline:
    1. Read all cards of a deck from the Markji OpenAPI (grouped by chapter).
    2. Convert each card (Markji syntax) to a book-style Markdown section.
    3. Optionally merge sections into a chapter document.
    4. Rebuild the target Feishu document (clear + rewrite) — "整篇重建" strategy.

Card conversion rules (see docs/card-authoring-policy.md):
    [T#,!!f3f4f6#<code line>]  ->  fenced code block (```cpp ... ```)
    [T#!rrggbb#<label>]        ->  dropped or kept as quote metadata
    question\\n---\\nanswer       ->  ## question + answer body
"""
from __future__ import annotations

import re
from typing import Any

from .maimemo import api_get

# ---------------------------------------------------------------- markdown


def markji_to_markdown(content: str) -> str:
    """Convert a single Markji card to a Markdown section."""
    front, sep, back = content.partition("\n---\n")
    if not sep:
        front, _, back = content.partition("---")
    lines = front.strip().splitlines()
    question = lines[0].strip() if lines else "?"
    tag = ""
    m = re.search(r"\[T#!([0-9a-fA-F]{6})#(.+?)\]", front)
    if m:
        tag = m.group(2).strip()

    out: list[str] = []
    code_buf: list[str] = []

    def flush_code() -> None:
        if code_buf:
            out.append("```cpp")
            out.extend(code_buf)
            out.append("```")
            out.append("")
            code_buf.clear()

    for raw_line in back.splitlines():
        ln = raw_line.strip()
        if not ln:
            flush_code()
            continue
        cm = re.match(r"\[T#,(?:!!)?([0-9a-fA-F]{6})?#([^\]]+)\](.*)$", ln)
        if cm:
            code_buf.append(cm.group(2) + cm.group(3).strip())
            continue
        flush_code()
        ln = re.sub(r"\[T#[^\]]*\]", "", ln).strip()
        if ln:
            out.append(ln)
    flush_code()

    md: list[str] = []
    if tag:
        md.append(f"> {tag}\n")
    md.append(f"## {question}\n")
    md.extend(out)
    return "\n".join(md).rstrip() + "\n"


def cards_to_book_document(
    cards: list[dict[str, Any]],
    title: str,
    subtitle: str | None = None,
) -> str:
    """Group cards into a book-style Markdown document (one document = one chapter)."""
    doc: list[str] = [f"# {title}", ""]
    if subtitle:
        doc.append(f"> {subtitle}")
        doc.append("")
    for i, card in enumerate(cards, 1):
        doc.append(markji_to_markdown(str(card.get("content", ""))))
        if i < len(cards):
            doc.append("---")
            doc.append("")
    return "\n".join(doc)


# ---------------------------------------------------------------- deck read


def fetch_deck_cards(deck_name: str, chapter_name: str | None = None) -> dict[str, Any]:
    """Return {deck, chapters, cards} for a deck by name.

    When chapter_name is given, cards are filtered to that chapter only and
    each card gets a ``chapter`` field (its owning chapter name).
    """
    decks_payload = api_get("/api/v1/markji/decks?limit=100", _token())
    decks = decks_payload.get("decks", [])
    deck = next((item for item in decks if item.get("name") == deck_name), None)
    if not deck:
        return {"deck": None, "chapters": [], "cards": []}
    payload = api_get(f"/api/v1/markji/decks/{deck['id']}/chapters?with_cards=true", _token())
    chapters = payload.get("chapters", [])
    cards = payload.get("cards", [])
    # map card id -> chapter name
    owner: dict[str, str] = {}
    for ch in chapters:
        for cid in ch.get("card_ids", []):
            owner[cid] = ch.get("name", "")
    for card in cards:
        card["chapter"] = owner.get(card.get("id"), "")
    if chapter_name:
        cards = [c for c in cards if c.get("chapter") == chapter_name]
    return {"deck": deck, "chapters": chapters, "cards": cards}


def _token() -> str:
    from .oidc import resolve_access_token

    return resolve_access_token()
