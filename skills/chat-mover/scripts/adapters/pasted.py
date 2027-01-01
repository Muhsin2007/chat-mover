"""A chat copied by hand into .txt or .md, with a speaker label on its own line or before the text."""
from __future__ import annotations

import re
from pathlib import Path

from ._base import Chat, Message, short_title

NAME = "pasted"
LABEL = "Copied chat (.txt, .md)"
USER = r"you said|you|user|human|me|вы сказали|вы|я|пользователь|siz|men"
AI = r"chatgpt said|chatgpt|claude|gemini|assistant|ai|ии|ассистент"
LINE = re.compile(rf"^\W*(?:(?P<u>{USER})|(?P<a>{AI}))\W*:\W*?(?P<rest>(?:\s.*)?)$", re.I)


def _read(path):
    return Path(path).read_text(encoding="utf-8-sig", errors="replace")


def detect(path):
    p = Path(path)
    if not p.is_file() or p.suffix.lower() not in (".txt", ".md"):
        return False
    hits = [LINE.match(x) for x in _read(p).splitlines()]
    return any(h and h["u"] for h in hits) and any(h and h["a"] for h in hits)


def read(path):
    msgs = []
    for line in _read(path).splitlines():
        h = LINE.match(line)
        if h:
            msgs.append(Message("user" if h["u"] else "assistant", h["rest"].strip()))
        elif msgs:
            msgs[-1].text += "\n" + line
    for m in msgs:
        m.text = m.text.strip()
    msgs = [m for m in msgs if m.text]
    return [Chat(Path(path).stem, short_title(msgs), NAME, "", msgs)]
