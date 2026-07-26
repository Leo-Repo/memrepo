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
