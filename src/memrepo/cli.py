from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .cards import export_cards, load_cards, validate_cards
from .feishu import list_nodes, publish_test, upsert_wiki_document
from .maimemo import apply_actions, check_markji_auth, inspect_markji, list_markji_chapters, list_markji_decks, load_actions, preview_actions
from .oidc import OidcError, build_auth_url, exchange_code, load_tokens, refresh_tokens, resolve_access_token
from .privacy import scan_paths
from .sync import cards_to_book_document, fetch_deck_cards


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="memrepo")
    subparsers = parser.add_subparsers(dest="command", required=True)

    privacy_parser = subparsers.add_parser("privacy")
    privacy_sub = privacy_parser.add_subparsers(dest="privacy_command", required=True)
    scan_parser = privacy_sub.add_parser("scan")
    scan_parser.add_argument("paths", nargs="*", default=["."])
    scan_parser.add_argument("--release", action="store_true", help="Fail on any finding.")

    cards_parser = subparsers.add_parser("cards")
    cards_sub = cards_parser.add_subparsers(dest="cards_command", required=True)
    validate_parser = cards_sub.add_parser("validate")
    validate_parser.add_argument("input")
    export_parser = cards_sub.add_parser("export")
    export_parser.add_argument("input")
    export_parser.add_argument("--format", choices=["markji", "csv"], default="markji")
    export_parser.add_argument("--output")

    maimemo_parser = subparsers.add_parser("maimemo")
    maimemo_sub = maimemo_parser.add_subparsers(dest="maimemo_command", required=True)
    apply_parser = maimemo_sub.add_parser("apply")
    apply_parser.add_argument("actions")
    mode = apply_parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True)
    mode.add_argument("--execute", action="store_true")
    inspect_parser = maimemo_sub.add_parser("inspect")
    inspect_parser.add_argument("--deck-name", required=True)
    inspect_parser.add_argument("--chapter-name")
    inspect_parser.add_argument("--card-query")
    list_decks_parser = maimemo_sub.add_parser("list-decks")
    list_decks_parser.add_argument("--limit", type=int, default=100)
    list_chapters_parser = maimemo_sub.add_parser("list-chapters")
    list_chapters_parser.add_argument("--deck-name", required=True)
    maimemo_sub.add_parser("check-auth")

    oidc_url_parser = maimemo_sub.add_parser("oidc-auth-url")
    oidc_url_parser.add_argument("--print-only", action="store_true", help="Print the URL without extra instructions.")
    oidc_exchange_parser = maimemo_sub.add_parser("oidc-exchange")
    oidc_exchange_parser.add_argument("code")
    maimemo_sub.add_parser("oidc-refresh")
    maimemo_sub.add_parser("oidc-status")

    sync_parser = subparsers.add_parser("sync")
    sync_parser.add_argument("--deck", required=True, help="Markji deck name to sync")
    sync_parser.add_argument("--chapter", default="", help="Only sync this chapter's cards")
    sync_parser.add_argument("--space-id", required=True, help="Feishu wiki space_id")
    sync_parser.add_argument("--title", required=True, help="Feishu document title")
    sync_parser.add_argument("--subtitle", default="", help="Document subtitle/quote")
    sync_parser.add_argument("--output", help="Also write the generated markdown to this file")

    feishu_parser = subparsers.add_parser("feishu")
    feishu_sub = feishu_parser.add_subparsers(dest="feishu_command", required=True)
    feishu_sub.add_parser("list-nodes")
    publish_test_parser = feishu_sub.add_parser("publish-test")
    mode = publish_test_parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True)
    mode.add_argument("--execute", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "privacy" and args.privacy_command == "scan":
            return _privacy_scan(args.paths, release=args.release)
        if args.command == "cards" and args.cards_command == "validate":
            return _cards_validate(args.input)
        if args.command == "cards" and args.cards_command == "export":
            return _cards_export(args.input, args.format, args.output)
        if args.command == "maimemo" and args.maimemo_command == "apply":
            return _maimemo_apply(args.actions, execute=args.execute)
        if args.command == "maimemo" and args.maimemo_command == "inspect":
            return _maimemo_inspect(args.deck_name, args.chapter_name, args.card_query)
        if args.command == "maimemo" and args.maimemo_command == "list-decks":
            return _maimemo_list_decks(args.limit)
        if args.command == "maimemo" and args.maimemo_command == "list-chapters":
            return _maimemo_list_chapters(args.deck_name)
        if args.command == "maimemo" and args.maimemo_command == "check-auth":
            return _maimemo_check_auth()
        if args.command == "maimemo" and args.maimemo_command == "oidc-auth-url":
            return _maimemo_oidc_auth_url(print_only=args.print_only)
        if args.command == "maimemo" and args.maimemo_command == "oidc-exchange":
            return _maimemo_oidc_exchange(args.code)
        if args.command == "maimemo" and args.maimemo_command == "oidc-refresh":
            return _maimemo_oidc_refresh()
        if args.command == "maimemo" and args.maimemo_command == "oidc-status":
            return _maimemo_oidc_status()
        if args.command == "sync":
            return _sync_deck_to_feishu(args)
        if args.command == "feishu" and args.feishu_command == "list-nodes":
            return _feishu_list_nodes()
        if args.command == "feishu" and args.feishu_command == "publish-test":
            return _feishu_publish_test(execute=args.execute)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


def _privacy_scan(paths: list[str], release: bool) -> int:
    findings = scan_paths(paths)
    if not findings:
        print("privacy scan passed")
        return 0
    for finding in findings:
        print(f"{finding.path}:{finding.line}: {finding.kind}: {finding.snippet}")
    if release:
        print(f"privacy scan failed: {len(findings)} finding(s)", file=sys.stderr)
        return 1
    return 0


def _cards_validate(path: str) -> int:
    cards = load_cards(path)
    issues = validate_cards(cards)
    if not issues:
        print(f"cards valid: {len(cards)} card(s)")
        return 0
    for issue in issues:
        print(f"card[{issue.index}] {issue.field}: {issue.message}")
    return 1


def _cards_export(path: str, output_format: str, output: str | None) -> int:
    cards = load_cards(path)
    issues = validate_cards(cards)
    if issues:
        for issue in issues:
            print(f"card[{issue.index}] {issue.field}: {issue.message}", file=sys.stderr)
        return 1
    rendered = export_cards(cards, output_format)
    if output:
        Path(output).write_text(rendered, encoding="utf-8")
        print(f"wrote {output}")
    else:
        print(rendered, end="")
    return 0


def _maimemo_apply(path: str, execute: bool) -> int:
    actions = load_actions(path)
    print(preview_actions(actions))
    results = apply_actions(actions, execute=execute)
    print("")
    for result in results:
        print(f"{result.operation}: {result.status}: {result.message}")
    return 0 if all(result.status in {"dry-run", "applied", "fallback"} for result in results) else 1


def _maimemo_inspect(deck_name: str, chapter_name: str | None, card_query: str | None) -> int:
    result = inspect_markji(deck_name, chapter_name=chapter_name, card_query=card_query)
    deck = result["deck"]
    if not deck:
        print("deck not found")
        return 1
    print(f"deck: {deck['name']} ({deck['id']}) status={deck.get('status')}")
    chapter = result["chapter"]
    if chapter:
        print(f"chapter: {chapter['name']} ({chapter['id']}) card_count={chapter['card_count']}")
    print(f"matching cards: {len(result['cards'])}")
    for card in result["cards"]:
        preview = card["content_preview"].replace("\n", "\\n")
        print(f"- card={card['id']} status={card.get('status')} updated={card.get('updated_time')} preview={preview}")
    return 0


def _maimemo_check_auth() -> int:
    result = check_markji_auth()
    print(f"{result.operation}: {result.status}: {result.message}")
    return 0 if result.status == "ok" else 1


def _maimemo_oidc_auth_url(print_only: bool = False) -> int:
    url = build_auth_url()
    if print_only:
        print(url)
        return 0
    print("Open the following URL in a browser, authorize, then paste the code:\n")
    print(url)
    print("\nThen run: python -m memrepo maimemo oidc-exchange <CODE>")
    return 0


def _maimemo_oidc_exchange(code: str) -> int:
    try:
        tokens = exchange_code(code)
    except OidcError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("authorization succeeded")
    print(f"scope: {tokens.get('scope')}")
    print(f"expires_in: {tokens.get('expires_in')}s")
    print("refresh_token:", "saved" if tokens.get("refresh_token") else "NOT ISSUED (need prompt=consent)")
    return 0


def _maimemo_oidc_refresh() -> int:
    try:
        tokens = refresh_tokens()
    except (OidcError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("refresh succeeded")
    print(f"scope: {tokens.get('scope')}")
    print(f"expires_in: {tokens.get('expires_in')}s")
    return 0


def _maimemo_oidc_status() -> int:
    try:
        token = resolve_access_token()
        tokens = load_tokens()
    except (OidcError, json.JSONDecodeError) as exc:
        print(f"status: unavailable ({exc})")
        return 1
    saved_at = int(tokens.get("saved_at", 0))
    expires_in = int(tokens.get("expires_in", 0))
    print(f"status: ok (token {token[:8]}..., refresh={'yes' if tokens.get('refresh_token') else 'no'}, "
          f"expires_in={expires_in}s, saved_at={saved_at})")
    return 0


def _sync_deck_to_feishu(args: argparse.Namespace) -> int:
    """Sync a Markji deck into a Feishu wiki document (整篇重建)."""
    try:
        data = fetch_deck_cards(args.deck, chapter_name=args.chapter or None)
    except Exception as exc:
        print(f"error: fetch deck failed: {exc}", file=sys.stderr)
        return 2
    deck = data["deck"]
    if not deck:
        print(f"error: deck '{args.deck}' not found", file=sys.stderr)
        return 1
    cards = data["cards"]
    if args.chapter and not cards:
        available = [c.get("name") for c in data["chapters"]]
        print(f"error: chapter '{args.chapter}' not found in deck. Available: {available}", file=sys.stderr)
        return 1
    subtitle = args.subtitle or f"来源：墨墨记忆卡 {args.deck} 牌组 · 自动同步"
    md_doc = cards_to_book_document(cards, args.title, subtitle=subtitle)
    if args.output:
        Path(args.output).write_text(md_doc, encoding="utf-8")
        print(f"wrote markdown: {args.output}")
    try:
        result = upsert_wiki_document(args.space_id, args.title, md_doc)
    except Exception as exc:
        print(f"error: feishu publish failed: {exc}", file=sys.stderr)
        return 2
    print(f"synced: {result.get('action')} '{result.get('title')}' blocks={result.get('blocks')}")
    print(f"url: {result.get('url')}")
    return 0


def _maimemo_list_decks(limit: int) -> int:
    result = list_markji_decks(limit=limit)
    print(f"total={result.get('total')}")
    for deck in result["decks"]:
        print(f"- {deck.get('name')} ({deck.get('id')}) status={deck.get('status')}")
    return 0


def _maimemo_list_chapters(deck_name: str) -> int:
    result = list_markji_chapters(deck_name)
    deck = result["deck"]
    if not deck:
        print("deck not found")
        return 1
    print(f"deck: {deck.get('name')} ({deck.get('id')})")
    for chapter in result["chapters"]:
        print(f"- {chapter.get('name')} ({chapter.get('id')}) cards={chapter.get('card_count')}")
    return 0


def _feishu_list_nodes() -> int:
    payload = list_nodes()
    data = payload.get("data", {})
    items = data.get("items") or data.get("nodes") or []
    print(f"nodes: {len(items)}")
    for item in items[:20]:
        print(f"- {item.get('title')} type={item.get('obj_type')} has_child={item.get('has_child')}")
    return 0


def _feishu_publish_test(execute: bool) -> int:
    result = publish_test(execute=execute)
    print(f"{result.operation}: {result.status}: {result.message}")
    return 0 if result.status in {"dry-run", "applied"} else 1
