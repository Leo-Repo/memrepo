from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable


TEXT_SUFFIXES = {
    ".cfg",
    ".csv",
    ".env",
    ".example",
    ".ini",
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}

DEFAULT_EXCLUDES = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "cache",
    "dist",
    "exports",
    "logs",
    "venv",
}

ALLOWLIST_TOKENS = {
    "xxx",
    "xxxx",
    "xxxxx",
    "token",
    "your-token",
    "replace-with-your-runtime-token",
    "replace-me",
    "example",
    "placeholder",
    "bearer",
    "maimemo_token",
    "feishu_access_token",
    "client_secret",
}


@dataclass(frozen=True)
class PrivacyFinding:
    path: str
    line: int
    kind: str
    snippet: str


PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "bearer-token",
        re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{12,})"),
    ),
    (
        "secret-assignment",
        re.compile(
            r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|secret|token)\b"
            r"\s*[:=]\s*[\"']?([A-Za-z0-9._~+/=-]{12,})"
        ),
    ),
    ("china-phone", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "private-feishu-url",
        re.compile(r"https?://(?!open\.feishu\.cn)[A-Za-z0-9.-]*feishu\.cn/(?:docx?|wiki|base|sheets?)/[A-Za-z0-9_-]+"),
    ),
    (
        "real-name-field",
        re.compile(r"(?i)(真实姓名|real[_ -]?name|legal[_ -]?name)\s*[:：=]\s*[^\s,，。]+"),
    ),
]


def is_placeholder(value: str) -> bool:
    normalized = value.strip().strip("\"'`<>").lower()
    if not normalized:
        return True
    if normalized in ALLOWLIST_TOKENS:
        return True
    if normalized.startswith("${") and normalized.endswith("}"):
        return True
    if "example" in normalized or "placeholder" in normalized:
        return True
    if set(normalized) <= {"x", "*"}:
        return True
    return False


def _interesting_secret_match(match: re.Match[str]) -> bool:
    groups = [group for group in match.groups() if group]
    candidate = groups[-1] if groups else match.group(0)
    if "os.environ" in candidate:
        return False
    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\(", candidate):
        return False
    if re.match(r"^[a-z_][a-z0-9_]*$", candidate):
        return False
    return not is_placeholder(candidate)


def scan_text(text: str, path: str = "<memory>") -> list[PrivacyFinding]:
    findings: list[PrivacyFinding] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS:
            for match in pattern.finditer(line):
                if kind in {"bearer-token", "secret-assignment"} and not _interesting_secret_match(match):
                    continue
                if kind == "email" and match.group(0).lower().endswith("@example.com"):
                    continue
                snippet = line.strip()
                if len(snippet) > 160:
                    snippet = snippet[:157] + "..."
                findings.append(PrivacyFinding(path=path, line=line_number, kind=kind, snippet=snippet))
    return findings


def iter_files(paths: Iterable[Path]) -> Iterable[Path]:
    for path in paths:
        if not path.exists():
            continue
        if path.is_file():
            if is_text_file(path):
                yield path
            continue
        for child in path.rglob("*"):
            if any(part in DEFAULT_EXCLUDES for part in child.parts):
                continue
            if child.is_file() and is_text_file(child):
                yield child


def is_text_file(path: Path) -> bool:
    if path.name in {".gitignore", ".env.example"}:
        return True
    return path.suffix.lower() in TEXT_SUFFIXES


def scan_paths(paths: Iterable[str | Path]) -> list[PrivacyFinding]:
    file_paths = [Path(path) for path in paths]
    findings: list[PrivacyFinding] = []
    for file_path in iter_files(file_paths):
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        findings.extend(scan_text(text, str(file_path)))
    return findings
