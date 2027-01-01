"""Claude (web, desktop, mobile) data export: .zip, folder or conversations.json."""
from __future__ import annotations

from ._base import Chat, Message, conversations, first_conversation, iso

NAME = "claude_web"
LABEL = "Claude data export"


def detect(path):
    c = first_conversation(path)
    return bool(c) and "chat_messages" in c


def read(path):
    chats = []
    for c in conversations(path):
        msgs = []
        for m in c.get("chat_messages") or []:
            blocks = [b.get("text") or "" for b in m.get("content") or []
                      if isinstance(b, dict) and b.get("type") == "text"]
            text = "\n".join(b for b in blocks if b.strip()) or m.get("text") or ""
            for f in (m.get("attachments") or []) + (m.get("files") or []):
                text += f"\n[file: {f.get('file_name') or 'unnamed'}]"
            if text.strip():
                role = "user" if m.get("sender") == "human" else "assistant"
                msgs.append(Message(role, text.strip(), iso(m.get("created_at"))))
        chats.append(Chat(c.get("uuid") or "", c.get("name") or "Untitled", NAME,
                          iso(c.get("updated_at")), msgs))
    return chats
