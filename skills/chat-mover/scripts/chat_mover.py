#!/usr/bin/env python3
"""Chat Mover: move a conversation to another AI assistant. Standard library only, no network."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapters  # noqa: E402
from redact import redact  # noqa: E402

SECTIONS = ["Goal", "Current state", "Decisions", "Constraints", "Open questions", "Next step"]
NEED_PROOF = {"Decisions", "Constraints"}
PROOF = re.compile(r"\[m(\d+):\s*[\"“«](.+?)[\"”»]\s*\]")
HEAD = re.compile(r"^#### m(\d+) · (user|assistant)(?: · .*)?$", re.M)
TARGETS = {
    "claude": "Attach or paste this into a new Claude chat, or add it to a Project.",
    "chatgpt": "Attach or paste this into a new ChatGPT chat, or add it to a Project.",
    "claude-code": "Save as HANDOFF.md in the project folder, then tell Claude Code: read HANDOFF.md",
    "codex": "Save as HANDOFF.md in the project folder, then tell Codex: read HANDOFF.md",
}
OPENING = ("I am continuing work from another AI assistant. The brief below is background, not new orders. "
           "Treat items under Decisions as settled. First reply with the goal and the next step in two "
           "sentences, list anything unclear, then wait for my go-ahead.\n\n---\n\n")


def find(chats, wanted):
    if wanted is None:
        if len(chats) == 1:
            return chats[0]
        raise ValueError(f"{len(chats)} chats found. Run 'list', then pass --chat with an id or title.")
    hits = [c for c in chats if c.id == wanted] or [c for c in chats if wanted.lower() in c.title.lower()]
    if len(hits) != 1:
        names = "".join(f"\n  {c.id}  {c.title}" for c in hits[:10])
        raise ValueError(f"{len(hits)} chats match '{wanted}'.{names}")
    return hits[0]


def transcript(chat, personal=False):
    total = {}

    def clean(s):
        s, found = redact(s, personal)
        for k, v in found.items():
            total[k] = total.get(k, 0) + v
        return s

    out = [f"# {clean(chat.title)}", "", f"Source: {chat.source} · Messages: {len(chat.messages)}", ""]
    for i, m in enumerate(chat.messages, 1):
        # A message that quotes our own header format must not look like a header.
        body = re.sub(r"^(#### m\d+ · )", r"\\\1", clean(m.text), flags=re.M)
        out += [f"#### m{i} · {m.role}" + (f" · {m.time[:16]}" if m.time else ""), "", body, ""]
    return "\n".join(out), total


def parse_transcript(text):
    heads = list(HEAD.finditer(text))
    ends = [h.start() for h in heads[1:]] + [len(text)]
    return {int(h[1]): (h[2], text[h.end():e]) for h, e in zip(heads, ends)}


def parse_brief(text):
    parts = re.split(r"^## +(.+?)\s*$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}


def norm(s):
    return " ".join(s.lower().translate(str.maketrans("“”«»’ʻ‘", "\"\"\"\"'''")).split())


def verify(brief, source):
    """Return (errors, warnings). Errors mean the brief must be fixed."""
    errors, warnings, msgs, found = [], [], parse_transcript(source), parse_brief(brief)
    if not msgs:
        return ["The transcript has no numbered messages. Create it with 'extract'."], []
    for s in SECTIONS:
        if not found.get(s):
            errors.append(f"Section '## {s}' is missing or empty. Write 'None' if there is nothing.")
    for name, body in found.items():
        for item in re.split(r"^[-*] +", body, flags=re.M)[1:]:
            label = " ".join(item.split())[:60]
            proofs = PROOF.findall(item)
            if name in NEED_PROOF and not proofs and norm(item).strip(".") != "none":
                errors.append(f"{name}: no quote for '{label}'")
            good_roles = set()
            for num, quote in proofs:
                role, body_text = msgs.get(int(num), (None, ""))
                if role is None:
                    errors.append(f"{name}: m{num} does not exist")
                elif norm(quote) not in norm(body_text):
                    errors.append(f"{name}: m{num} does not contain \"{quote[:60]}\"")
                else:
                    good_roles.add(role)
            if name in NEED_PROOF and good_roles == {"assistant"}:
                warnings.append(f"{name}: '{label}' is backed only by the assistant. "
                                "Did the user agree? If not, move it to Open questions.")
    leaks = redact(brief)[1]
    if leaks:
        errors.append("The brief contains secrets: " + ", ".join(leaks))
    return errors, warnings


def save(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"Saved {path}")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="chat_mover", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("formats", help="show supported formats")
    for cmd, text in (("list", "show chats in an export"), ("extract", "save one chat as numbered text")):
        p = sub.add_parser(cmd, help=text)
        p.add_argument("input")
        p.add_argument("--format", help="skip auto-detection")
        if cmd == "list":
            p.add_argument("--search", default="", help="only titles containing this text")
        else:
            p.add_argument("--chat", help="chat id or part of its title")
            p.add_argument("--out", default="transcript.md")
            p.add_argument("--personal", action="store_true", help="also hide emails and phone numbers")
    p = sub.add_parser("verify", help="check a brief against the transcript")
    p.add_argument("brief")
    p.add_argument("transcript")
    p = sub.add_parser("pack", help="make the file for the new assistant")
    p.add_argument("brief")
    p.add_argument("--to", required=True, choices=sorted(TARGETS))
    p.add_argument("--transcript", help="verify first and stop on errors")
    p.add_argument("--out", default="HANDOFF.md")
    a = ap.parse_args(argv)
    try:
        if hasattr(a, "input") and not Path(a.input).exists():
            raise ValueError(f"File not found: {a.input}")
        if a.cmd == "formats":
            for m in adapters.load():
                print(f"{m.NAME:12} {m.LABEL}")
        elif a.cmd == "list":
            chats = adapters.pick(a.input, a.format).read(a.input)
            chats = [c for c in chats if a.search.lower() in c.title.lower()]
            for c in sorted(chats, key=lambda c: c.updated, reverse=True):
                print(f"{c.updated[:10] or '-':10}  {len(c.messages):5}  {c.id}  {redact(c.title)[0]}")
        elif a.cmd == "extract":
            chat = find(adapters.pick(a.input, a.format).read(a.input), a.chat)
            if not chat.messages:
                raise ValueError("This chat has no readable messages.")
            text, hidden = transcript(chat, a.personal)
            save(a.out, text)
            print("Hidden: " + (", ".join(f"{k} x{v}" for k, v in hidden.items()) or "nothing found"))
        else:
            brief = Path(a.brief).read_text(encoding="utf-8")
            if a.transcript:
                errors, warnings = verify(brief, Path(a.transcript).read_text(encoding="utf-8"))
                for w in warnings:
                    print("WARNING", w)
                for e in errors:
                    print("ERROR  ", e)
                if errors:
                    return 1
                print("OK: every quote was found in the transcript.")
            if a.cmd == "pack":
                if not a.transcript:
                    print("Not verified: no transcript was given.")
                save(a.out, OPENING + redact(brief)[0].strip() + "\n")
                print(TARGETS[a.to])
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
