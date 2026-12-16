"""Bot registry.

Every module in this folder whose name does not start with "_" is imported, and
every `Bot` subclass defined in it with a `name` is registered. So: add a file,
get a bot. No list to edit.

    from bots import BOTS, make_bot
    bot = make_bot("alphabeta", depth=3)
"""
from __future__ import annotations

import importlib
import pkgutil

from .base import Bot

__all__ = ["Bot", "BOTS", "make_bot", "parse_bot_args"]


def _discover() -> dict[str, type[Bot]]:
    registry: dict[str, type[Bot]] = {}
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_") or info.name == "base":
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        for obj in vars(module).values():
            if (isinstance(obj, type) and issubclass(obj, Bot) and obj is not Bot
                    and obj.__module__ == module.__name__ and obj.name):
                if obj.name in registry:
                    raise ValueError(f"two bots are named {obj.name!r}: "
                                     f"{registry[obj.name].__module__} and {module.__name__}")
                registry[obj.name] = obj
    return dict(sorted(registry.items()))


BOTS: dict[str, type[Bot]] = _discover()


def _convert(value: str):
    low = value.lower()
    if low in ("true", "false"):
        return low == "true"
    for cast in (int, float):
        try:
            return cast(value)
        except ValueError:
            pass
    return value


def parse_bot_args(pairs: list[str] | str | None) -> dict:
    """["depth=3", "book=books/x.gz"] or "depth=3 book=..." -> {"depth": 3, "book": "..."}"""
    if not pairs:
        return {}
    if isinstance(pairs, str):
        pairs = pairs.split()
    out = {}
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"bot argument {pair!r} must look like key=value")
        key, value = pair.split("=", 1)
        out[key.strip()] = _convert(value.strip())
    return out


def make_bot(name: str, seed: int | None = None, **options) -> Bot:
    if name not in BOTS:
        raise KeyError(f"unknown bot {name!r}; available: {', '.join(BOTS)}")
    return BOTS[name](seed=seed, **options)
