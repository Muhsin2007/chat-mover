# Contributing

Small pull requests are welcome, including your first one. Russian and Uzbek are fine in issues.

**Never upload a real chat.** Make up a short sample with the same structure.

## Add a format

1. Create `skills/chat-mover/scripts/adapters/NAME.py`:

   ```python
   from ._base import Chat, Message

   NAME = "gemini"
   LABEL = "Gemini export"

   def detect(path):
       """True only if the file is surely this format."""

   def read(path):
       """Return a list of Chat objects. Use the roles 'user' and 'assistant' only."""
   ```

   `claude_web.py` is the easiest example to copy.
2. Create `tests/fixtures/NAME/input.json` (or `.jsonl`, `.txt`) with your made-up sample.
3. Create `tests/fixtures/NAME/expected.json` with the title and messages you expect.
4. Run `python -m unittest discover -s tests`. Your adapter is found and tested automatically.

Use only the standard library. Leave out hidden reasoning, system prompts and tool output.

## Other ways to help

- Add a speaker label in your language to `pasted.py`
- Add a secret pattern to `redact.py`, with a test
- Translate the README
- Report a format that stopped working

See [starter tasks](docs/starter-tasks.md).
