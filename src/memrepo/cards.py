from __future__ import annotations

from dataclasses import dataclass
import csv
import io
import json
from pathlib import Path
from typing import Any

from .privacy import scan_text


VALID_CARD_TYPES = {"qa", "cloze", "multiple_choice", "note"}
REQUIRED_FIELDS = {"deck", "card_type", "front", "back", "source"}


@dataclass(frozen=True)
class ValidationIssue:
    index: int
    field: str
    message: str


def load_cards(path: str | Path) -> list[dict[str, Any]]:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    if file_path.suffix.lower() == ".jsonl":
        cards = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        payload = json.loads(text)
        if isinstance(payload, list):
            cards = payload
        elif isinstance(payload, dict) and isinstance(payload.get("cards"), list):
            cards = payload["cards"]
        else:
            raise ValueError("Card file must be a JSON array, JSONL, or an object with a cards array.")
    if not all(isinstance(card, dict) for card in cards):
        raise ValueError("Every card must be a JSON object.")
    return cards


def validate_cards(cards: list[dict[str, Any]]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    seen_keys: set[tuple[str, str, str]] = set()
    for index, card in enumerate(cards):
        missing = REQUIRED_FIELDS - set(card)
        for field in sorted(missing):
            issues.append(ValidationIssue(index, field, "missing required field"))

        card_type = card.get("card_type")
        if card_type not in VALID_CARD_TYPES:
            issues.append(ValidationIssue(index, "card_type", f"must be one of {sorted(VALID_CARD_TYPES)}"))

        for field in ("deck", "front", "back"):
            value = card.get(field)
            if not isinstance(value, str) or not value.strip():
                issues.append(ValidationIssue(index, field, "must be a non-empty string"))

        source = card.get("source")
        if not isinstance(source, dict):
            issues.append(ValidationIssue(index, "source", "must be an object"))
        elif not source.get("title"):
            issues.append(ValidationIssue(index, "source.title", "must be present"))

        if card_type == "multiple_choice":
            options = card.get("options")
            if not isinstance(options, list) or len(options) < 2:
                issues.append(ValidationIssue(index, "options", "multiple choice cards need at least two options"))
            if not card.get("answer"):
                issues.append(ValidationIssue(index, "answer", "multiple choice cards need an answer"))

        if card_type == "cloze":
            front = str(card.get("front", ""))
            if "{{c" not in front and "__" not in front:
                issues.append(ValidationIssue(index, "front", "cloze cards should include {{c1::...}} or __ blanks"))

        key = (
            str(card.get("deck", "")).strip().lower(),
            str(card.get("front", "")).strip().lower(),
            str(card.get("back", "")).strip().lower(),
        )
        if key in seen_keys:
            issues.append(ValidationIssue(index, "front", "duplicate card content"))
        seen_keys.add(key)

        serialized = json.dumps(card, ensure_ascii=False)
        for finding in scan_text(serialized, path=f"card[{index}]"):
            issues.append(ValidationIssue(index, "privacy", f"{finding.kind}: {finding.snippet}"))
    return issues


def export_markji(cards: list[dict[str, Any]]) -> str:
    chunks: list[str] = []
    for card in cards:
        deck = card.get("deck", "Untitled Deck")
        chapter = card.get("chapter", "Default")
        card_type = card.get("card_type", "qa")
        tags = ", ".join(card.get("tags", []) or [])
        chunks.append(f"# {deck}")
        chunks.append(f"## {chapter}")
        chunks.append(f"[{card_type}]")
        chunks.append(f"Q: {card.get('front', '').strip()}")
        chunks.append(f"A: {card.get('back', '').strip()}")
        if card_type == "multiple_choice":
            for option in card.get("options", []) or []:
                chunks.append(f"- {option}")
            chunks.append(f"Answer: {card.get('answer', '')}")
        if tags:
            chunks.append(f"Tags: {tags}")
        source = card.get("source") or {}
        if source.get("title"):
            chunks.append(f"Source: {source.get('title')}")
        chunks.append("---")
    return "\n".join(chunks).strip() + "\n"


def export_csv(cards: list[dict[str, Any]]) -> str:
    output = io.StringIO()
    fieldnames = [
        "deck",
        "chapter",
        "card_type",
        "front",
        "back",
        "options",
        "answer",
        "tags",
        "source_title",
        "source_url",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for card in cards:
        source = card.get("source") or {}
        writer.writerow(
            {
                "deck": card.get("deck", ""),
                "chapter": card.get("chapter", ""),
                "card_type": card.get("card_type", ""),
                "front": card.get("front", ""),
                "back": card.get("back", ""),
                "options": json.dumps(card.get("options", []), ensure_ascii=False),
                "answer": card.get("answer", ""),
                "tags": ",".join(card.get("tags", []) or []),
                "source_title": source.get("title", ""),
                "source_url": source.get("url", ""),
            }
        )
    return output.getvalue()


def export_cards(cards: list[dict[str, Any]], output_format: str) -> str:
    if output_format == "markji":
        return export_markji(cards)
    if output_format == "csv":
        return export_csv(cards)
    raise ValueError("output format must be markji or csv")
