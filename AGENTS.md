# AGENTS.md: instructions for AI coding assistants

This repo is a starter kit for writing chess bots in Python. A human gives you an idea for a
bot; your job is to implement it as a bot in `bots/`, prove it works, and measure it honestly.

## The contract (do not change it)
- A bot is a subclass of `bots.base.Bot` with a unique lowercase `name` and a method
  `choose_move(self, board: chess.Board) -> chess.Move`.
- Any module in `bots/` not starting with `_` is imported, and its `Bot` subclasses are
  registered by `name` (`bots/__init__.py`). Never add a manual registry.
- Constructor: `__init__(self, seed=None, **options)`; call `super().__init__(seed=seed, **options)`.
  Options come from `--bot-arg key=value` (CLI) or the UCI `BotArgs` option, already converted to
  int/float/bool where possible.
- `self.time_budget` (seconds or `None`) is set before each `choose_move`. Honour it when not `None`.
- `new_game()` is called before each game; `report()` may return one summary line.
- `choose_move` must return a legal move and leave `board` unchanged (push/pop symmetrically
  or work on a copy).

## How to add a bot
1. `python scripts/new_bot.py <name>` creates `bots/<name>.py` from `bots/_template.py`.
2. Implement `choose_move`. To build on the classical engine, subclass or copy
   `bots/alphabeta_bot.AlphaBetaBot` (e.g. override `evaluate`/`_order`), give it a new `name`.
3. Put the first docstring line of the module as a one-line description (shown by `--list`).
4. Heavy dependencies (torch, numpy, onnxruntime…) are imported **inside the bot's module**
   only, and listed in that module's docstring. Do not add them to `requirements.txt` unless the
   user asks; `main` must keep working with only `python-chess`.

## Verify every change (run these, report the output)
```bash
python -m pytest -q                                   # must stay green; new bots are tested automatically
python run_match.py --list                            # the bot appears
python run_match.py --bot <name> --opponent random --games 10 --pgn-out none
python run_match.py --bot <name> --bot-time 0.3 --opponent alphabeta --games 40 --pgn-out none --quiet
```
Stockfish comparisons need `engines/stockfish(.exe)`; if missing, run
`python scripts/get_stockfish.py` (downloads ~80 MB from the official GitHub release; ask the user
first if your environment requires permission for downloads).

## Measuring honestly
- Report W/D/L, the Elo difference **and its 95% interval** exactly as printed.
- Fewer than ~100 games cannot show a difference under ~100 Elo. Say so instead of claiming an
  improvement. A gain is "real" only if the interval excludes 0.
- Compare versions with the same `--seed`, `--games`, `--bot-time`, `--movetime`.
- Pick opponents where the score is between 20% and 80%.
- Always check `ms/move max` against the time budget. A bot that overruns loses online.

## Conventions
- Python ≥ 3.10, standard library + `python-chess` only in shared code.
- Don't edit `bots/base.py`, `bots/__init__.py`, the `run_match.py` CLI or `uci_engine.py`
  behaviour unless the user asks; other people's bots depend on them. If you must, keep backwards
  compatibility and update the README.
- Never commit `engines/`, `results/`, `data/`, `books/` or model weights over a few MB (see `.gitignore`).
- Experiments go in their own git branch; `main` is the clean starter.
- Keep the README sections in sync when you change commands or options.

## Lichess (only when the user asks to go online)
Follow `docs/lichess.md`. Facts from the official API docs: BOT upgrade needs an account with no
games played and is irreversible; engine assistance is allowed; challenge games only, no
UltraBullet; follow the ToS (no sandbagging, aborting, boosting); test with casual games.
Never handle the user's Lichess token yourself beyond writing it into a git-ignored local config
the user fills in.
