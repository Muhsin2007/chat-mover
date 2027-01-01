"""Shared types and helpers for adapters."""
from __future__ import annotations

import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

MAX_ENTRY = 2 * 1024 ** 3  # refuse absurdly large zip entries


@dataclass
class Message:
    role: str  # "user" or "assistant"
    text: str
    time: str = ""


@dataclass
class Chat:
    id: str
    title: str
    source: str
    updated: str = ""
    messages: list = field(default_factory=list)


def iso(ts) -> str:
    """Unix seconds or ISO string -> 'YYYY-MM-DDTHH:MM:SSZ' (UTC)."""
    if ts in (None, ""):
        return ""
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(ts)


def load_json_files(path, pattern):
    """Yield parsed JSON from a .json file, or from matching files in a .zip or folder."""
    path, rx = Path(path), re.compile(pattern)
    if path.is_dir():
        for p in sorted(path.iterdir()):
            if rx.fullmatch(p.name):
                yield json.loads(p.read_text(encoding="utf-8-sig"))
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for info in sorted(z.infolist(), key=lambda i: i.filename):
                if rx.fullmatch(info.filename.rsplit("/", 1)[-1]):
                    if info.file_size > MAX_ENTRY:
                        raise ValueError(f"{info.filename} is too large")
                    yield json.loads(z.read(info).decode("utf-8-sig"))
    elif path.suffix == ".json":
        yield json.loads(path.read_text(encoding="utf-8-sig"))


def conversations(path):
    """All conversation objects of a ChatGPT or Claude data export."""
    for data in load_json_files(path, r"conversations(-\d+)?\.json|.*\.json" if Path(path).is_file()
                                and Path(path).suffix == ".json" else r"conversations(-\d+)?\.json"):
        for c in data if isinstance(data, list) else [data]:
            if isinstance(c, dict):
                yield c


def first_conversation(path):
    try:
        return next(conversations(path), None)
    except (ValueError, OSError, zipfile.BadZipFile):
        return None


def jsonl(path):
    """Yield JSON objects, skipping broken lines (a crash can cut the last one)."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def short_title(messages) -> str:
    for m in messages:
        if m.role == "user" and m.text.strip():
            return " ".join(m.text.split())[:70]
    return "Untitled"
