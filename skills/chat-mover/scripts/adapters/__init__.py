"""Adapters turn one chat format into a list of Chat objects.

Every .py file in this folder (not starting with "_") is loaded automatically.
It must define NAME, LABEL, detect(path) -> bool and read(path) -> list[Chat].
"""
from __future__ import annotations

import importlib
import pkgutil

ORDER_LAST = "pasted"  # plain text matches loosely, so it is tried last


def load():
    names = sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))
    names.sort(key=lambda n: n == ORDER_LAST)
    return [importlib.import_module(f"{__name__}.{n}") for n in names]


def pick(path, name=None):
    mods = load()
    if name:
        for m in mods:
            if m.NAME == name:
                return m
        raise ValueError(f"Unknown format '{name}'. Known: {', '.join(m.NAME for m in mods)}")
    for m in mods:
        if m.detect(path):
            return m
    raise ValueError("Format not recognised. Known: " + ", ".join(m.NAME for m in mods))
