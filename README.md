# Chat Mover

**Switch AI assistants without explaining everything again.**

Chat Mover turns a long conversation into a one-page brief that another assistant can pick up. It works with ChatGPT, Claude, Claude Code and Codex.

[Русский](README.ru.md) · [Add your assistant](CONTRIBUTING.md)

## Why not just ask for a summary?

A summary can turn the assistant's suggestions into your decisions. Chat Mover checks for that:

- **Quotes are checked.** Each decision must quote a real message. A script confirms that the words are there.
- **Your decisions stay yours.** If only the assistant said it, you get a warning.
- **Secrets are hidden.** API keys, tokens, passwords and card numbers are replaced before anything is saved.
- **The script works offline.** It makes no network requests. Your assistant still reads the extracted text.

```text
WARNING Decisions: 'Open at 7:00' is backed only by the assistant. Did the user agree?
ERROR   Decisions: m14 does not contain "we love Morning Lamp"
```

## Install

Claude Code, Codex and other agents that support skills:

```bash
npx skills add Muhsin2007/chat-mover
```

In the Claude app, upload `chat-mover.skill` in the Skills settings. Code execution must be on.

## Use

Tell your assistant:

> Move my ChatGPT chat about the coffee shop to Claude. Here is my export.

> This chat is too long. Make a brief so I can continue in a new one.

Or run the script yourself. It needs Python 3.9+ and no packages:

```bash
cd skills/chat-mover
python scripts/chat_mover.py list export.zip --search coffee
python scripts/chat_mover.py extract export.zip --chat coffee --out transcript.md
# write brief.md, see references/brief-template.md
python scripts/chat_mover.py pack brief.md --to claude --transcript transcript.md
```

## Supported formats

| From | File |
|---|---|
| ChatGPT | data export: `.zip`, folder or `conversations*.json` |
| Claude web, desktop, mobile | data export: `.zip`, folder or `conversations.json` |
| Claude Code | `~/.claude/projects/**/*.jsonl` |
| Codex | `~/.codex/sessions/**/rollout-*.jsonl` |
| Anything else | text copied into `.txt` or `.md` with speaker labels |

Is yours missing? [Adding a format](CONTRIBUTING.md) takes one Python file and one sample.

## Limits

- Files and images are not moved. The transcript notes where most of them were.
- Secret detection uses patterns and can miss things. Read the brief before sharing it.
- A checked quote proves the words were said, not that the brief understood them correctly.
- Export formats change without notice. If yours fails, [open an issue](../../issues) with a made-up sample, not your real chat.

## Similar tools

To resume a full coding session in another tool, use a session converter such as [session-porter](https://github.com/liwala/session-porter) or [handoff](https://github.com/sopig/handoff). [handover](https://github.com/shouvikkkk/handover) also makes checked handoffs, for coding sessions. Chat Mover also covers ordinary web chats and produces a short brief, not a full copy.

## License

MIT
