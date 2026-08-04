from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from typing import Any
from urllib import error, parse, request

from .maimemo import load_dotenv


BASE_URL = "https://open.feishu.cn/open-apis"


@dataclass(frozen=True)
class FeishuResult:
    operation: str
    status: str
    message: str


def normalize_token(token: str) -> str:
    token = token.strip()
    if token.lower().startswith("bearer "):
        return token[7:].strip()
    return token


def load_feishu_context() -> dict[str, str]:
    load_dotenv()
    token = resolve_access_token()
    if not token:
        raise RuntimeError("Configure FEISHU_ACCESS_TOKEN or FEISHU_APP_ID + FEISHU_APP_SECRET.")

    config_text = Path("memrepo.private.yaml").read_text(encoding="utf-8") if Path("memrepo.private.yaml").exists() else ""
    space_id = _first_yaml_value(config_text, "space_id") or _first_env_list_value("FEISHU_SPACE_ALLOWLIST")
    root_node_token = _first_yaml_value(config_text, "root_node_token")
    if not space_id:
        raise RuntimeError("No Feishu space_id found in FEISHU_SPACE_ALLOWLIST or memrepo.private.yaml.")
    return {
        "token": normalize_token(token),
        "space_id": space_id,
        "root_node_token": root_node_token or "",
    }


def resolve_access_token() -> str:
    app_id = os.environ.get("FEISHU_APP_ID", "").strip()
    app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
    if app_id and app_secret:
        payload = _request_json_without_auth(
            "POST",
            "/auth/v3/tenant_access_token/internal",
            {"app_id": app_id, "app_secret": app_secret},
        )
        return payload.get("tenant_access_token", "") or payload.get("data", {}).get("tenant_access_token", "")
    return os.environ.get("FEISHU_ACCESS_TOKEN", "")


def _first_env_list_value(key: str) -> str:
    value = os.environ.get(key, "")
    return next((part.strip() for part in value.split(",") if part.strip()), "")


def _first_yaml_value(text: str, key: str) -> str:
    match = re.search(rf"^\s*{re.escape(key)}\s*:\s*[\"']?([^\"'\n#]+)", text, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def list_nodes(space_id: str | None = None, parent_node_token: str | None = None) -> dict[str, Any]:
    ctx = load_feishu_context()
    params = {"page_size": "20"}
    if parent_node_token is None:
        parent_node_token = ctx.get("root_node_token") or ""
    if parent_node_token:
        params["parent_node_token"] = parent_node_token
    selected_space_id = space_id or ctx["space_id"]
    return _request_json(
        "GET",
        f"/wiki/v2/spaces/{parse.quote(selected_space_id)}/nodes?" + parse.urlencode(params),
        None,
        ctx["token"],
    )


def publish_test(execute: bool = False) -> FeishuResult:
    ctx = load_feishu_context()
    title = "MemRepo 测试发布"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"MemRepo 飞书发布测试",
        f"时间：{timestamp}",
        "状态：墨墨记忆卡到飞书知识库的写入通路测试。",
        "内容：C++ 牌组已按原子化、结构化、美观化原则拆分卡牌。",
        "安全：本文档不包含 API token、账号凭证或私人配置。",
    ]
    if not execute:
        parent = "configured root_node_token" if ctx.get("root_node_token") else "wiki root"
        return FeishuResult("feishu_publish_test", "dry-run", f"Would create '{title}' under {parent}.")

    node_body: dict[str, Any] = {"obj_type": "docx", "node_type": "origin", "title": title}
    if ctx.get("root_node_token"):
        node_body["parent_node_token"] = ctx["root_node_token"]
    created = _request_json("POST", f"/wiki/v2/spaces/{parse.quote(ctx['space_id'])}/nodes", node_body, ctx["token"])
    node = created.get("data", {}).get("node", {})
    document_id = node.get("obj_token")
    node_token = node.get("node_token")
    if not document_id:
        raise RuntimeError("Feishu created node but did not return obj_token/document id.")

    children = [_text_block(line) for line in lines]
    _request_json(
        "POST",
        f"/docx/v1/documents/{parse.quote(document_id)}/blocks/{parse.quote(document_id)}/children",
        {"children": children, "index": -1},
        ctx["token"],
    )
    safe_node = f"{node_token[:8]}..." if node_token else "unknown"
    return FeishuResult("feishu_publish_test", "applied", f"Created '{title}' node={safe_node}.")


def _text_block(content: str) -> dict[str, Any]:
    return {"block_type": 2, "text": {"elements": [{"text_run": {"content": content}}]}}


def create_wiki_document(space_id: str, title: str, parent_node_token: str = "") -> dict[str, Any]:
    """Create a docx wiki node and return its node_token / obj_token / url."""
    ctx = load_feishu_context()
    node_body: dict[str, Any] = {"obj_type": "docx", "node_type": "origin", "title": title}
    if parent_node_token:
        node_body["parent_node_token"] = parent_node_token
    created = _request_json(
        "POST", f"/wiki/v2/spaces/{parse.quote(space_id)}/nodes", node_body, ctx["token"]
    )
    node = created.get("data", {}).get("node", {})
    return {
        "node_token": node.get("node_token"),
        "document_id": node.get("obj_token"),
        "url": node.get("url"),
        "title": node.get("title") or title,
    }


def list_wiki_documents(space_id: str) -> list[dict[str, Any]]:
    """List top-level wiki nodes of a space (title -> node_token / obj_token)."""
    ctx = load_feishu_context()
    payload = _request_json(
        "GET", f"/wiki/v2/spaces/{parse.quote(space_id)}/nodes?page_size=50", None, ctx["token"]
    )
    items = payload.get("data", {}).get("items", [])
    result = []
    for item in items:
        node = item.get("node", item)
        result.append(
            {
                "title": node.get("title"),
                "node_token": node.get("node_token"),
                "document_id": node.get("obj_token"),
                "obj_type": node.get("obj_type"),
                "url": node.get("url"),
            }
        )
    return result


def clear_document(document_id: str) -> None:
    """Delete all child blocks of a document (keep the page root block)."""
    ctx = load_feishu_context()
    payload = _request_json(
        "GET", f"/docx/v1/documents/{parse.quote(document_id)}/blocks?page_size=500", None, ctx["token"]
    )
    items = payload.get("data", {}).get("items", [])
    top = [it.get("block_id") for it in items if it.get("parent_id") == document_id]
    if not top:
        return
    body = {"start_index": 0, "end_index": len(top)}
    _request_json(
        "DELETE",
        f"/docx/v1/documents/{parse.quote(document_id)}/blocks/{parse.quote(document_id)}/children/batch_delete",
        body,
        ctx["token"],
    )


def update_wiki_title(space_id: str, node_token: str, title: str) -> None:
    """Rename a wiki node."""
    ctx = load_feishu_context()
    _request_json(
        "POST",
        f"/wiki/v2/spaces/{parse.quote(space_id)}/nodes/{parse.quote(node_token)}/update_title",
        {"title": title},
        ctx["token"],
    )


def _md_text_element(content: str) -> dict[str, Any]:
    return {"text_run": {"content": content}}


_INLINE_RE = re.compile(r"(`[^`\n]+`|\*\*(.+?)\*\*)")


def _md_elements(content: str) -> list[dict[str, Any]]:
    """Parse **bold** and `inline code` markers into styled text runs.

    Feishu text_run supports text_element_style with inline_code/bold, so
    markdown inline markers must be converted — raw backticks render literally.
    """
    elements: list[dict[str, Any]] = []
    pos = 0
    for m in _INLINE_RE.finditer(content):
        if m.start() > pos:
            elements.append(_md_text_element(content[pos : m.start()]))
        token = m.group(0)
        if token.startswith("`"):
            elements.append(
                {
                    "text_run": {
                        "content": token[1:-1],
                        "text_element_style": {"inline_code": True},
                    }
                }
            )
        else:
            elements.append(
                {
                    "text_run": {
                        "content": token[2:-2],
                        "text_element_style": {"bold": True},
                    }
                }
            )
        pos = m.end()
    if pos < len(content):
        elements.append(_md_text_element(content[pos:]))
    return elements or [_md_text_element("")]


def _md_text_block(content: str) -> dict[str, Any]:
    return {"block_type": 2, "text": {"elements": _md_elements(content)}}


def _md_heading(level: int, content: str) -> dict[str, Any]:
    bt = {1: 3, 2: 4, 3: 5}[level]
    field = {1: "heading1", 2: "heading2", 3: "heading3"}[level]
    return {"block_type": bt, field: {"elements": _md_elements(content)}}


def _md_code(content: str) -> dict[str, Any]:
    return {"block_type": 14, "code": {"elements": [_md_text_element(content)]}}


def _md_quote(content: str) -> dict[str, Any]:
    return {"block_type": 15, "quote": {"elements": _md_elements(content)}}


def _md_bullet(content: str) -> dict[str, Any]:
    return {"block_type": 12, "bullet": {"elements": _md_elements(content)}}


def markdown_to_blocks(md_text: str) -> list[dict[str, Any]]:
    """Convert book-style Markdown to Feishu docx blocks (block_type verified: h1=3, h2=4, h3=5, code=14, quote=15, bullet=12, text=2)."""
    blocks: list[dict[str, Any]] = []
    lines = md_text.splitlines()
    i, in_code, code_buf = 0, False, []
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            if in_code:
                blocks.append(_md_code("\n".join(code_buf)))
                code_buf, in_code = [], False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue
        if not s:
            i += 1
            continue
        if s.startswith("# "):
            blocks.append(_md_heading(1, s[2:]))
        elif s.startswith("## "):
            blocks.append(_md_heading(2, s[3:]))
        elif s.startswith("### "):
            blocks.append(_md_heading(3, s[4:]))
        elif s.startswith("> "):
            blocks.append(_md_quote(s[2:]))
        elif s.startswith("| "):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            data_rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
            if len(data_rows) >= 2:
                # 表格降级为要点列表（手机端友好）：表头行加粗 + 数据行要点。
                # 注意：不做真表格块（block_type 31/32），保持移动端可读性。
                blocks.append(_md_bullet(" | ".join(f"**{c}**" for c in data_rows[0])))
                for r in data_rows[1:]:
                    blocks.append(_md_bullet(" | ".join(r)))
            continue
        elif s.startswith("- "):
            blocks.append(_md_bullet(s[2:]))
        else:
            blocks.append(_md_text_block(s))
        i += 1
    if code_buf:
        blocks.append(_md_code("\n".join(code_buf)))
    return blocks


def publish_markdown(document_id: str, md_text: str, chunk_size: int = 20) -> int:
    """Write markdown content into a docx document, returning blocks written."""
    ctx = load_feishu_context()
    blocks = markdown_to_blocks(md_text)
    written = 0
    for start in range(0, len(blocks), chunk_size):
        chunk = blocks[start : start + chunk_size]
        _request_json(
            "POST",
            f"/docx/v1/documents/{parse.quote(document_id)}/blocks/{parse.quote(document_id)}/children",
            {"children": chunk, "index": -1},
            ctx["token"],
        )
        written += len(chunk)
    return written


def upsert_wiki_document(
    space_id: str,
    title: str,
    md_text: str,
    parent_node_token: str = "",
) -> dict[str, Any]:
    """Create or fully rebuild (整篇重建) a wiki document from markdown.

    - If a top-level node with the same title exists, clear it and rewrite.
    - Otherwise create a new node, then write the content.
    Returns {node_token, document_id, url, action}.
    """
    existing = [n for n in list_wiki_documents(space_id) if n.get("title") == title]
    if existing:
        doc = existing[0]
        clear_document(doc["document_id"])
        written = publish_markdown(doc["document_id"], md_text)
        return {**doc, "action": "rebuilt", "blocks": written}
    created = create_wiki_document(space_id, title, parent_node_token=parent_node_token)
    written = publish_markdown(created["document_id"], md_text)
    return {**created, "action": "created", "blocks": written}


def _request_json(method: str, api_path: str, body: dict[str, Any] | None, token: str) -> dict[str, Any]:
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
            payload = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        raise RuntimeError(f"Feishu HTTP {exc.code}: {_safe_error_body(exc)}") from exc
    if isinstance(payload, dict) and payload.get("code") not in (0, None):
        raise RuntimeError(f"Feishu API error {payload.get('code')}: {payload.get('msg')}")
    return payload


def _request_json_without_auth(method: str, api_path: str, body: dict[str, Any] | None) -> dict[str, Any]:
    url = BASE_URL.rstrip("/") + "/" + api_path.lstrip("/")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        url,
        data=data,
        method=method,
        headers={"Accept": "application/json", "Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        raise RuntimeError(f"Feishu HTTP {exc.code}: {_safe_error_body(exc)}") from exc
    if isinstance(payload, dict) and payload.get("code") not in (0, None):
        raise RuntimeError(f"Feishu API error {payload.get('code')}: {payload.get('msg')}")
    return payload


def _safe_error_body(exc: error.HTTPError) -> str:
    raw = exc.read(1200).decode("utf-8", errors="replace").strip()
    return raw or str(exc.reason)
