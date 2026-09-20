"""MaiMemo vocabulary (墨墨背单词 / "记单词") domain client.

Manages word-books (词本 / notepad) and word cards (释义 / 助记 / 例句) via the
``memo`` domain of the MaiMemo open API.

Scope requirement
-----------------
The shared MaiMemo apikey (``MAIMEMO_TOKEN``) authorizes BOTH the markji
(记忆卡) and memo (背单词) domains. Prefer the apikey directly (resolved
2026-08: memo also works with the same apikey as markji). OIDC with scope
``open.memo.content`` is a legacy fallback only when no apikey is set.

Endpoint notes learned from the platform (2026-08):
- ``interpretation`` POST requires ``tags`` AND ``status``.
- ``phrase`` POST requires ``tags`` AND ``origin``, and the sentence MUST contain
  the headword or one of its inflections (otherwise ``phrase_voc_missing``).
- ``note`` POST does NOT take tags; it needs ``note_type`` + ``note``.
- ``tags`` only accepts a fixed exam-category vocabulary (see VALID_TAGS); custom
  tags such as "生词"/"学习" are rejected with "无效的标签". Notepad-level tags
  are silently dropped, so use the notepad *title* and *chapter* structure for
  user categorization instead.
- The ``study/*`` endpoints (学习记录/进度/添加单词) returned 404 as of 2026-08
  (公测下线) — do not rely on them.
- Rapid creation hits ``interpretation_create_limitation``; throttle calls.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://open.maimemo.com/open/api/v1/memo"

# Fixed exam-category tag vocabulary accepted by interpretation/phrase.
VALID_TAGS = ["考研", "四级", "六级", "雅思", "托福", "专四", "专八", "GRE", "GMAT", "SAT", "BEC"]

# Default card tag. Override per-user via MAIMEMO_VOCAB_TAG (kept local/private,
# NOT committed). The platform's own spec example uses "考研", so that is the
# neutral fallback here.
DEFAULT_TAG = os.environ.get("MAIMEMO_VOCAB_TAG", "考研")

# Suggested mnemonic strategies for the 记单词 paradigm (note_type field).
NOTE_TYPES = ["词源", "谐音", "词根词缀", "拆分联想", "形近"]

VALID_STATUSES = ["PUBLISHED", "UNPUBLISHED", "DELETED"]

# Headword sentence probe (must contain the headword for phrase creation).
SENTENCE_PROBE = "This is a test sentence."


class VocabError(RuntimeError):
    """Raised when a memo-domain API call fails."""


def _token() -> str:
    # The shared MaiMemo apikey (MAIMEMO_TOKEN) authorizes BOTH the markji
    # (记忆卡) and memo (背单词) domains. Prefer it directly; OIDC is only a
    # legacy fallback when no apikey is configured.
    token = os.environ.get("MAIMEMO_TOKEN", "").strip()
    if token:
        return token
    from .oidc import resolve_access_token

    return resolve_access_token()


def _request(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    url = BASE_URL.rstrip("/") + "/" + path.lstrip("/")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {_token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            payload = {"errors": [{"msg": f"HTTP {exc.code}"}]}
        err = (payload.get("errors") or [{}])[0]
        raise VocabError(f"{err.get('code', 'HTTP %d' % exc.code)}: {err.get('msg', '')} {err.get('info', '')}".strip()) from exc


def _data(payload: dict[str, Any]) -> dict[str, Any]:
    return payload.get("data", {}) if isinstance(payload, dict) else {}


# ------------------------------------------------------------------ notepads

def list_notepads(limit: int = 10, offset: int = 0) -> list[dict[str, Any]]:
    """List word-books (brief view — no ``content`` field). ``limit`` caps at 10."""
    if limit > 10:
        limit = 10
    payload = _request("GET", f"/notepads?limit={limit}&offset={offset}")
    return _data(payload).get("notepads", [])


def get_notepad(notepad_id: str) -> dict[str, Any]:
    """Full word-book detail, including ``content`` and parsed ``list``."""
    return _data(_request("GET", f"/notepads/{notepad_id}")).get("notepad", {})


def create_notepad(title: str, brief: str = "", content: str = "", status: str = "PUBLISHED") -> dict[str, Any]:
    """Create a word-book. ``content`` is chapter text (``# 章节`` + one word/line)."""
    if status not in VALID_STATUSES:
        raise VocabError(f"invalid status {status!r}")
    payload = _request("POST", "/notepads", {"notepad": {
        "title": title, "brief": brief, "content": content, "status": status,
    }})
    return _data(payload).get("notepad", {})


def update_notepad(notepad_id: str, title: str | None = None, brief: str | None = None,
                   content: str | None = None, status: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if title is not None:
        body["title"] = title
    if brief is not None:
        body["brief"] = brief
    if content is not None:
        body["content"] = content
    if status is not None:
        body["status"] = status
    payload = _request("POST", f"/notepads/{notepad_id}", {"notepad": body})
    return _data(payload).get("notepad", {})


# ----------------------------------------------------------------- vocabulary

def get_vocabulary(spelling: str) -> dict[str, Any] | None:
    """Return the ``{id, spelling}`` vocabulary record, or None if not found."""
    payload = _request("GET", f"/vocabulary?spelling={urllib.parse.quote(spelling)}")
    return _data(payload).get("voc")


def ensure_vocabulary(spelling: str) -> str:
    """Return the vocabulary id for a spelling, creating/querying as needed."""
    voc = get_vocabulary(spelling)
    if voc and voc.get("id"):
        return voc["id"]
    # Query by spelling list (batch endpoint) to be safe.
    payload = _request("POST", "/vocabulary/query", {"spellings": [spelling]})
    items = _data(payload).get("vocabulary") or _data(payload).get("list") or []
    for item in items:
        if item.get("spelling") == spelling and item.get("id"):
            return item["id"]
    raise VocabError(f"vocabulary not found for {spelling!r}; add it in the app first")


# ------------------------------------------------------- card components (释义/助记/例句)

def add_interpretation(voc_id: str, interpretation: str, tags: list[str] | None = None) -> dict[str, Any]:
    tags = tags or [DEFAULT_TAG]
    _validate_tags(tags)
    payload = _request("POST", "/interpretations", {"interpretation": {
        "voc_id": voc_id, "interpretation": interpretation, "tags": tags, "status": "PUBLISHED",
    }})
    return _data(payload).get("interpretation", {})


def add_note(voc_id: str, note: str, note_type: str = "词源") -> dict[str, Any]:
    payload = _request("POST", "/notes", {"note": {
        "voc_id": voc_id, "note_type": note_type, "note": note,
    }})
    return _data(payload).get("note", {})


def add_phrase(voc_id: str, phrase: str, interpretation: str,
               tags: list[str] | None = None, origin: str = "自建") -> dict[str, Any]:
    tags = tags or [DEFAULT_TAG]
    _validate_tags(tags)
    payload = _request("POST", "/phrases", {"phrase": {
        "voc_id": voc_id, "phrase": phrase, "interpretation": interpretation,
        "tags": tags, "origin": origin,
    }})
    return _data(payload).get("phrase", {})


def _validate_tags(tags: list[str]) -> None:
    for tag in tags:
        if tag not in VALID_TAGS:
            raise VocabError(
                f"invalid tag {tag!r}; memo tags accept only {VALID_TAGS}"
            )


def list_card(voc_id: str) -> dict[str, list[dict[str, Any]]]:
    """Return ``{interpretations, notes, phrases}`` for a word."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path, key in [("/interpretations", "interpretations"), ("/notes", "notes"), ("/phrases", "phrases")]:
        payload = _request("GET", f"{path}?voc_id={voc_id}")
        out[key] = _data(payload).get(key, [])
    return out


def delete_interpretation(intp_id: str) -> None:
    _request("DELETE", f"/interpretations/{intp_id}")


def delete_note(note_id: str) -> None:
    _request("DELETE", f"/notes/{note_id}")


def delete_phrase(phrase_id: str) -> None:
    _request("DELETE", f"/phrases/{phrase_id}")


# ------------------------------------------------------------------- high-level

def add_word_to_notepad(notepad_id: str, spelling: str, chapter: str | None = None) -> dict[str, Any]:
    """Append a word to a notepad's content under an optional chapter."""
    notepad = get_notepad(notepad_id)
    content = notepad.get("content") or ""
    lines = [ln for ln in content.splitlines() if ln.strip()]
    target = chapter.strip() if chapter else None
    if target:
        # Insert under the chapter if present, otherwise append a new chapter.
        if f"# {target}" not in lines and f"#{target}" not in lines:
            lines.append(f"# {target}")
        if spelling not in lines:
            idx = next((i for i, ln in enumerate(lines) if ln.strip().lstrip("# ").strip() == target), -1)
            if idx >= 0:
                lines.insert(idx + 1, spelling)
            else:
                lines.append(spelling)
    elif spelling not in lines:
        lines.append(spelling)
    new_content = "\n".join(lines)
    return update_notepad(notepad_id, content=new_content)


def add_word(spelling: str, interpretation: str | None = None, note: str | None = None,
             note_type: str = "词源", phrase: str | None = None, phrase_interpretation: str | None = None,
             notepad_id: str | None = None, chapter: str | None = None,
             tag: str = DEFAULT_TAG) -> dict[str, Any]:
    """Add a full word card (记单词) in one call.

    Ensures the vocabulary record exists, attaches 释义/助记/例句 when provided,
    and appends the spelling to the target notepad (chapter optional).
    """
    voc_id = ensure_vocabulary(spelling)
    result: dict[str, Any] = {"voc_id": voc_id, "spelling": spelling}
    if interpretation:
        result["interpretation"] = add_interpretation(voc_id, interpretation, [tag])
    if note:
        result["note"] = add_note(voc_id, note, note_type)
    if phrase:
        result["phrase"] = add_phrase(voc_id, phrase, phrase_interpretation or "", [tag])
    if notepad_id:
        result["notepad"] = add_word_to_notepad(notepad_id, spelling, chapter)
    return result
