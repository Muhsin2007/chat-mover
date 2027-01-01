"""Replace secrets with labels before anything is written to disk."""
from __future__ import annotations

import re

SECRETS = [
    ("PRIVATE_KEY", r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"),
    ("ANTHROPIC_KEY", r"\bsk-ant-[\w-]{20,}"),
    ("OPENAI_KEY", r"\bsk-(?:proj-)?[\w-]{20,}"),
    ("GITHUB_TOKEN", r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,})"),
    ("AWS_KEY", r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    ("GOOGLE_KEY", r"\bAIza[\w-]{35}"),
    ("SLACK_TOKEN", r"\bxox[abprs]-[\w-]{10,}"),
    ("TELEGRAM_TOKEN", r"\b\d{8,10}:[\w-]{35}\b"),
    ("JWT", r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"),
]
ASSIGN = re.compile(
    r"(?i)\b((?:[\w-]*(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token))|пароль)"
    r"(\"?\s*[:=]\s*[\"']?)(?!\[)([^\s\"',;]{6,})")
URL_PASSWORD = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s/:@]+:)[^\s/@]+(?=@)", re.I)
CARD = re.compile(r"(?<![\d-])\d(?:[ -]?\d){12,18}(?![\d-])")
PERSONAL = [
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("PHONE", r"(?<!\w)\+\d[\d ()-]{8,16}\d"),
]


def _luhn(s):
    d = [int(x) for x in s if x.isdigit()][::-1]
    return (sum(d[::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])) % 10 == 0


def redact(text, personal=False):
    """Return (clean_text, {label: count})."""
    found = {}

    def mark(label):
        found[label] = found.get(label, 0) + 1
        return f"[REDACTED {label}]"

    for label, rx in SECRETS + (PERSONAL if personal else []):
        text = re.sub(rx, lambda m, l=label: mark(l), text, flags=re.S)
    text = ASSIGN.sub(lambda m: m[1] + m[2] + mark("SECRET"), text)
    text = URL_PASSWORD.sub(lambda m: m[1] + mark("URL_PASSWORD"), text)
    text = CARD.sub(lambda m: mark("CARD") if _luhn(m[0]) else m[0], text)
    return text, found
