"""Codex session: ~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl"""
from __future__ import annotations

from itertools import islice
from pathlib import Path

from ._base import Chat, Message, jsonl, short_title

NAME = "codex"
LABEL = "Codex session (rollout .jsonl)"
NOISE = ("<environment_context>", "<user_instructions>", "# AGENTS.md instructions", "<permissions")


def detect(path):
    p = Path(path)
    return p.suffix == ".jsonl" and any(
        r.get("type") in ("session_meta", "response_item") and isinstance(r.get("payload"), dict)
        for r in islice(jsonl(p), 50))


def read(path):
    path = Path(path)
    sid, last, msgs, typed = path.stem, "", [], []
    for r in jsonl(path):
        p, ts = r.get("payload") or {}, r.get("timestamp") or ""
        kind = (r.get("type"), p.get("type"))
        if r.get("type") == "session_meta":
            sid = p.get("id") or sid
        elif kind == ("event_msg", "user_message"):
            typed.append((len(msgs), Message("user", p.get("message") or "", ts)))
        elif kind == ("response_item", "message") and p.get("role") in ("user", "assistant"):
            texts = [b.get("text") or "" for b in p.get("content") or [] if isinstance(b, dict)]
            text = "\n".join(t for t in texts if t.strip() and not t.lstrip().startswith(NOISE))
            if text:
                msgs.append(Message(p["role"], text, ts))
        elif kind[0] == "response_item" and kind[1] in ("function_call", "custom_tool_call"):
            msgs.append(Message("assistant", f"[tool: {p.get('name')}]", ts))
        last = ts or last
    if not any(m.role == "user" for m in msgs):  # some versions log typed text only as events
        for at, m in reversed(typed):
            msgs.insert(at, m)
    merged = []
    for m in msgs:
        if merged and m.role == "assistant" == merged[-1].role:
            merged[-1].text += "\n" + m.text
        else:
            merged.append(m)
    return [Chat(sid, short_title(merged), NAME, last, merged)]
