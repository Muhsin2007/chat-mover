"""ChatGPT data export: .zip, folder, conversations.json or conversations-000.json."""
from __future__ import annotations

from ._base import Chat, Message, conversations, first_conversation, iso

NAME = "chatgpt"
LABEL = "ChatGPT data export"
KEEP = {"text", "multimodal_text"}


def detect(path):
    c = first_conversation(path)
    return bool(c) and "mapping" in c


def _text(content):
    out = []
    for part in content.get("parts") or []:
        if isinstance(part, str):
            out.append(part)
        elif isinstance(part, dict):
            out.append(part.get("text") or "[file or image]")
    return "\n".join(p for p in out if p.strip())


def read(path):
    chats = []
    for c in conversations(path):
        nodes = c.get("mapping") or {}
        # Edited prompts create branches. Follow only the one the user last saw.
        cur, branch, seen = c.get("current_node"), [], set()
        if cur not in nodes:
            leaves = [k for k, n in nodes.items() if not n.get("children")]
            cur = leaves[-1] if leaves else None
        while cur in nodes and cur not in seen:
            seen.add(cur)
            branch.append(nodes[cur])
            cur = nodes[cur].get("parent")
        msgs = []
        for n in reversed(branch):
            m = n.get("message") or {}
            role = (m.get("author") or {}).get("role")
            content = m.get("content") or {}
            if role not in ("user", "assistant") or content.get("content_type") not in KEEP:
                continue
            if (m.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
                continue
            text = _text(content)
            if text:
                msgs.append(Message(role, text, iso(m.get("create_time"))))
        chats.append(Chat(c.get("conversation_id") or c.get("id") or "", c.get("title") or "Untitled",
                          NAME, iso(c.get("update_time")), msgs))
    return chats
