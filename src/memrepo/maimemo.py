from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Any
from urllib import error, request


BASE_URL = "https://open.maimemo.com/open"


@dataclass(frozen=True)
class ApplyResult:
    operation: str
    status: str
    message: str


@dataclass(frozen=True)
class ApiError(RuntimeError):
    status: int
    message: str

    def __str__(self) -> str:
        return f"HTTP {self.status}: {self.message}"


def load_actions(path: str | Path) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(payload, list):
        actions = payload
    elif isinstance(payload, dict) and isinstance(payload.get("actions"), list):
        actions = payload["actions"]
    else:
        raise ValueError("Action file must be a JSON array or an object with an actions array.")
    if not all(isinstance(action, dict) for action in actions):
        raise ValueError("Every action must be a JSON object.")
    return actions


def load_dotenv(path: str | Path = ".env") -> None:
    file_path = Path(path)
    if not file_path.exists():
        return
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


def preview_actions(actions: list[dict[str, Any]]) -> str:
    lines = ["MemRepo Markji/MaiMemo action preview", ""]
    for number, action in enumerate(actions, start=1):
        operation = action.get("operation", "<missing>")
        target = action.get("target", {})
        confirm = action.get("confirm_apply", False)
        lines.append(f"{number}. operation={operation} confirm_apply={confirm}")
        if target:
            lines.append(f"   target={json.dumps(target, ensure_ascii=False, sort_keys=True)}")
        if operation == "create_card":
            lines.append("   note=create_card will call the official Markji CreateCard endpoint when executed.")
    return "\n".join(lines)


def apply_actions(actions: list[dict[str, Any]], execute: bool = False) -> list[ApplyResult]:
    load_dotenv()
    if not execute:
        return [
            ApplyResult(
                operation=str(action.get("operation", "<missing>")),
                status="dry-run",
                message="No remote write was attempted.",
            )
            for action in actions
        ]

    results: list[ApplyResult] = []
    for action in actions:
        operation = str(action.get("operation", ""))
        if action.get("confirm_apply") is not True:
            results.append(ApplyResult(operation, "blocked", "confirm_apply=true is required for remote writes."))
            continue
        if operation == "create_card":
            results.append(_create_card(action))
            continue
        if operation == "update_card":
            results.append(_update_card(action))
            continue
        if operation == "upload_file":
            results.append(
                ApplyResult(
                    operation,
                    "fallback",
                    "File upload endpoint mapping is not configured; export a local file for manual import.",
                )
            )
            continue
        results.append(ApplyResult(operation or "<missing>", "blocked", "Unsupported operation."))
    return results


def _update_card(action: dict[str, Any]) -> ApplyResult:
    target = action.get("target") or {}
    deck_id = target.get("deck_id")
    card_id = target.get("card_id")
    payload = action.get("payload")
    configured_path_template = os.environ.get("MEMREPO_MAIMEMO_UPDATE_CARD_PATH_TEMPLATE", "")
    if not configured_path_template or "replace-after-confirming" in configured_path_template:
        path_template = "/api/v1/markji/decks/{deck_id}/cards/{card_id}"
    else:
        path_template = configured_path_template
    grammar_version = int(action.get("grammar_version", 3))
    content = _content_from_payload(payload)
    if not deck_id:
        return ApplyResult("update_card", "blocked", "target.deck_id is required.")
    if not card_id:
        return ApplyResult("update_card", "blocked", "target.card_id is required.")
    if not content:
        return ApplyResult("update_card", "blocked", "payload.content or payload.front/back is required.")
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        return ApplyResult("update_card", "blocked", "MAIMEMO_TOKEN is not configured in the runtime environment.")

    api_path = path_template.format(deck_id=deck_id, card_id=card_id)
    body = {
        "deck_id": deck_id,
        "card_id": card_id,
        "card": {"content": content, "grammar_version": grammar_version},
    }
    return _request_json("POST", api_path, body, token, "update_card")


def _create_card(action: dict[str, Any]) -> ApplyResult:
    target = action.get("target") or {}
    deck_id = target.get("deck_id")
    chapter_id = target.get("chapter_id")
    payload = action.get("payload")
    grammar_version = int(action.get("grammar_version", 3))
    content = _content_from_payload(payload)
    if not deck_id:
        return ApplyResult("create_card", "blocked", "target.deck_id is required.")
    if not chapter_id:
        return ApplyResult("create_card", "blocked", "target.chapter_id is required.")
    if not content:
        return ApplyResult("create_card", "blocked", "payload.content or payload.front/back is required.")
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        return ApplyResult("create_card", "blocked", "MAIMEMO_TOKEN is not configured in the runtime environment.")
    body = {"card": {"content": content, "grammar_version": grammar_version}}
    if "order" in action:
        body["order"] = action["order"]
    return _request_json("POST", f"/api/v1/markji/decks/{deck_id}/chapters/{chapter_id}/cards", body, token, "create_card")


def _content_from_payload(payload: Any) -> str:
    if isinstance(payload, dict) and isinstance(payload.get("content"), str):
        return payload["content"].strip()
    if isinstance(payload, dict) and payload.get("front") and payload.get("back"):
        return f"{payload['front']}\n\n{payload['back']}".strip()
    return ""


def _request_json(method: str, api_path: str, body: dict[str, Any] | None, token: str, operation: str) -> ApplyResult:
    token = normalize_bearer_token(token)
    url = BASE_URL.rstrip("/") + "/" + api_path.lstrip("/")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            response_text = response.read().decode("utf-8")
            payload = json.loads(response_text) if response_text.strip() else {}
            if isinstance(payload, dict) and payload.get("success") is False:
                return ApplyResult(operation, "failed", _safe_payload_message(payload))
            return ApplyResult(operation, "applied", f"HTTP {response.status}")
    except error.HTTPError as exc:
        if exc.code in {401, 403}:
            return ApplyResult(operation, "auth-failed", "Token is invalid, expired, or lacks permission.")
        if exc.code == 429:
            return ApplyResult(operation, "rate-limited", "Rate limit reached; retry later.")
        return ApplyResult(operation, "failed", f"HTTP {exc.code}: {_safe_error_body(exc)}")
    except OSError as exc:
        return ApplyResult(operation, "failed", str(exc))


def api_get(api_path: str, token: str) -> dict[str, Any]:
    token = normalize_bearer_token(token)
    url = BASE_URL.rstrip("/") + "/" + api_path.lstrip("/")
    req = request.Request(
        url,
        method="GET",
        headers={"Accept": "application/json", "Authorization": f"Bearer {token}"},
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            if isinstance(payload, dict) and payload.get("success") is True and isinstance(payload.get("data"), dict):
                return payload["data"]
            return payload
    except error.HTTPError as exc:
        raise ApiError(exc.code, _safe_error_body(exc)) from exc


def normalize_bearer_token(token: str) -> str:
    token = token.strip()
    if token.lower().startswith("bearer "):
        return token[7:].strip()
    return token


def inspect_markji(deck_name: str, chapter_name: str | None = None, card_query: str | None = None) -> dict[str, Any]:
    load_dotenv()
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        raise RuntimeError("MAIMEMO_TOKEN is not configured in the runtime environment.")
    decks_payload = api_get("/api/v1/markji/decks?limit=100", token)
    decks = decks_payload.get("decks", [])
    deck = next((item for item in decks if item.get("name") == deck_name), None)
    if not deck:
        return {"deck": None, "chapter": None, "cards": []}
    chapters_payload = api_get(f"/api/v1/markji/decks/{deck['id']}/chapters?with_cards=true", token)
    chapters = chapters_payload.get("chapters", [])
    cards = chapters_payload.get("cards", [])
    chapter = None
    if chapter_name:
        chapter = next((item for item in chapters if item.get("name") == chapter_name), None)
    filtered_cards = cards
    if chapter and chapter.get("card_ids"):
        allowed_ids = set(chapter["card_ids"])
        filtered_cards = [card for card in filtered_cards if card.get("id") in allowed_ids]
    if card_query:
        filtered_cards = [card for card in filtered_cards if card_query in str(card.get("content", ""))]
    return {
        "deck": _public_deck(deck),
        "chapter": _public_chapter(chapter) if chapter else None,
        "cards": [_public_card(card) for card in filtered_cards],
    }


def list_markji_decks(limit: int = 100) -> dict[str, Any]:
    load_dotenv()
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        raise RuntimeError("MAIMEMO_TOKEN is not configured in the runtime environment.")
    payload = api_get(f"/api/v1/markji/decks?limit={limit}", token)
    decks = [_public_deck(deck) for deck in payload.get("decks", [])]
    return {"total": payload.get("total"), "decks": decks}


def list_markji_chapters(deck_name: str) -> dict[str, Any]:
    load_dotenv()
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        raise RuntimeError("MAIMEMO_TOKEN is not configured in the runtime environment.")
    decks_payload = api_get("/api/v1/markji/decks?limit=100", token)
    decks = decks_payload.get("decks", [])
    deck = next((item for item in decks if item.get("name") == deck_name), None)
    if not deck:
        return {"deck": None, "chapters": []}
    chapters_payload = api_get(f"/api/v1/markji/decks/{deck['id']}/chapters?with_cards=true", token)
    chapters = [_public_chapter(chapter) for chapter in chapters_payload.get("chapters", [])]
    return {"deck": _public_deck(deck), "chapters": chapters}


def check_markji_auth() -> ApplyResult:
    load_dotenv()
    token = os.environ.get("MAIMEMO_TOKEN")
    if not token:
        return ApplyResult("auth_check", "blocked", "MAIMEMO_TOKEN is not configured in the runtime environment.")
    try:
        payload = api_get("/api/v1/markji/decks?limit=1", token)
    except ApiError as exc:
        return ApplyResult("auth_check", "failed", str(exc))
    total = payload.get("total", "unknown")
    return ApplyResult("auth_check", "ok", f"Markji deck API is reachable; total={total}.")


def _public_deck(deck: dict[str, Any]) -> dict[str, Any]:
    return {"id": deck.get("id"), "name": deck.get("name"), "status": deck.get("status")}


def _public_chapter(chapter: dict[str, Any] | None) -> dict[str, Any] | None:
    if not chapter:
        return None
    return {"id": chapter.get("id"), "name": chapter.get("name"), "card_count": len(chapter.get("card_ids", []))}


def _public_card(card: dict[str, Any]) -> dict[str, Any]:
    content = str(card.get("content", ""))
    return {
        "id": card.get("id"),
        "status": card.get("status"),
        "content_preview": content[:220],
        "updated_time": card.get("updated_time"),
    }


def _safe_error_body(exc: error.HTTPError) -> str:
    raw = exc.read(1200).decode("utf-8", errors="replace").strip()
    if not raw:
        return exc.reason
    redacted = raw
    for key in ("access_token", "refresh_token", "token", "authorization"):
        redacted = redacted.replace(key, f"{key[:2]}***")
    return redacted


def _safe_payload_message(payload: dict[str, Any]) -> str:
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        messages = []
        for item in errors:
            if isinstance(item, dict):
                code = item.get("code", "unknown")
                msg = item.get("msg", "")
                info = item.get("info", "")
                messages.append(" ".join(part for part in [str(code), str(msg), str(info)] if part))
        return "; ".join(messages) or "API returned success=false."
    return "API returned success=false."
