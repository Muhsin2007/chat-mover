"""Claude Code session: ~/.claude/projects/<project>/<session>.jsonl"""
from __future__ import annotations

import re
from itertools import islice
from pathlib import Path

from ._base import Chat, Message, jsonl, short_title

NAME = "claude_code"
LABEL = "Claude Code session (.jsonl)"
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
NOISE = ("<command-", "<local-command", "<task-notification", "Caveat: The messages below")


def detect(path):
    p = Path(path)
    return p.suffix == ".jsonl" and any(
        r.get("type") in ("user", "assistant") and isinstance(r.get("message"), dict)
        for r in islice(jsonl(p), 200))


def _tool(b):
    args = b.get("input") or {}
    hint = args.get("file_path") or args.get("description") or args.get("command") or ""
    return f"[tool: {b.get('name')} {' '.join(str(hint).split())[:120]}]".replace(" ]", "]")


def read(path):
    path, msgs, title, last = Path(path), [], "", ""
    for r in jsonl(path):
        if r.get("type") == "summary":
            title = r.get("summary") or title
        if r.get("type") not in ("user", "assistant") or r.get("isMeta") or r.get("isSidechain"):
            continue
        content = (r.get("message") or {}).get("content")
        if isinstance(content, str):
            parts = [content]
        else:
            parts = []
            for b in content or []:
                if b.get("type") == "text":
                    parts.append(b.get("text") or "")
                elif b.get("type") == "tool_use":
                    parts.append(_tool(b))
        parts = [REMINDER.sub("", p).strip() for p in parts]
        text = "\n".join(p for p in parts if p and not p.startswith(NOISE))
        if not text:
            continue
        last = r.get("timestamp") or last
        # One answer is stored as many rows, so glue neighbours together.
        if msgs and r["type"] == "assistant" == msgs[-1].role:
            msgs[-1].text += "\n" + text
        else:
            msgs.append(Message(r["type"], text, r.get("timestamp") or ""))
    return [Chat(path.stem, title or short_title(msgs), NAME, last, msgs)]
