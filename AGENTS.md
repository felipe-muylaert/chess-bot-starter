# AGENTS.md: instructions for AI coding assistants

This repo is a starter kit for writing chess bots in Python. A human gives you an idea for a
bot; your job is to implement it as a bot in `bots/`, prove it works, and measure it honestly.

## Start here: the six stages
Find out which stage the human is at, then go in order. Each stage has one command that says
whether you may move on (stages 1–3: exit code 0). **Run it and show its output; don't claim a stage is done without it.**

| Stage | Goal | Gate |
|---|---|---|
| 1. Install | Python packages, Stockfish | `python scripts/check_setup.py` |
| 2. Test | the repo works on this machine | `python -m pytest -q` |
| 3. Build | the human's idea as a bot | `python scripts/validate_bot.py <name>` |
| 4. Measure locally | estimated Elo with an interval | `python run_match.py ...` (see below) |
| 5. Go online | the bot plays on Lichess, casual games | human watches a few games finish cleanly |
| 6. Official rating | a public Lichess rating | `python scripts/lichess_rating.py <account>` says `established` |

Stages 1–4 are offline after the install. Stages 5–6 only when the human asks for them.
`check_setup.py`, `validate_bot.py` and `lichess_rating.py` accept `--json`.

**Ask the human first** before: downloading Stockfish (~80 MB), creating any account, switching to
rated games, pushing to a remote. **Only the human can**: sign up on Lichess, create the token,
type the token into `config.yml`, and decide on the irreversible BOT upgrade. Never ask for the
token in chat and never print `config.yml`.

### Stage 1: install
Needs Python 3.10+ and git. Run from the repo root. Use a virtual environment:

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| create | `python -m venv .venv` (or `py -m venv .venv`) | `python3 -m venv .venv` |
| activate | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| if your shell forgets the activation | call `.venv\Scripts\python.exe` instead of `python` | call `.venv/bin/python` |

```bash
python -m pip install -r requirements.txt    # python-chess and pytest, nothing else
python scripts/get_stockfish.py              # optional, ask first: official Stockfish, ~80 MB
python scripts/check_setup.py                # prints the exact fix for anything missing
```
Expected ending: `READY: next, python -m pytest -q`. Without Stockfish everything works except
`--opponent stockfish`.

### Stage 2: test
`python -m pytest -q` takes ~10 s. Expected: all passed. If it fails before you changed anything, it's a
setup problem: go back to stage 1 instead of editing the tests.

## Stage 3: build a bot
### The contract (do not change it)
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

### How to add a bot
1. `python scripts/new_bot.py <name>` creates `bots/<name>.py` from `bots/_template.py`.
2. Implement `choose_move`. To build on the classical engine, subclass or copy
   `bots/alphabeta_bot.AlphaBetaBot` (e.g. override `evaluate`/`_order`), give it a new `name`.
3. Put the first docstring line of the module as a one-line description (shown by `--list`).
4. Heavy dependencies (torch, numpy, onnxruntime…) are imported **inside the bot's module**
   only, and listed in that module's docstring. Do not add them to `requirements.txt` unless the
   user asks; `main` must keep working with only `python-chess`.

### Validate every change (run these, report the output)
```bash
python -m pytest -q                       # must stay green; new bots are tested automatically
python scripts/validate_bot.py <name>     # legal, no crash, on time, works over UCI: PASS or FAIL
```
`validate_bot.py` is about correctness, not strength. On FAIL, fix the bot, not the validator.

## Stage 4: measure locally
Climb this ladder and stop at the first opponent the bot can't beat:
```bash
python run_match.py --bot <name> --bot-time 0.3 --opponent greedy    --games 40 --quiet
python run_match.py --bot <name> --bot-time 0.3 --opponent alphabeta --games 40 --quiet
python run_match.py --bot <name> --bot-time 0.3 --opponent stockfish --elo 1320 1600 --games 40 --quiet
```
40 games at 0.3 s/move take roughly 15–30 minutes per opponent; run long matches in the background.

- Report W/D/L, the Elo difference **and its 95% interval** exactly as printed.
- Fewer than ~100 games cannot show a difference under ~100 Elo. Say so instead of claiming an
  improvement. A gain is "real" only if the interval excludes 0.
- Compare versions with the same `--seed`, `--games`, `--bot-time`, `--movetime`.
- Pick opponents where the score is between 20% and 80%.
- Always check `ms/move max` against the time budget. A bot that overruns loses online.
- Call the result a **local estimate**. It is not a Lichess, FIDE or CCRL rating.

## Conventions
- Python ≥ 3.10, standard library + `python-chess` only in shared code.
- Don't edit `bots/base.py`, `bots/__init__.py`, the `run_match.py` CLI or `uci_engine.py`
  behaviour unless the user asks; other people's bots depend on them. If you must, keep backwards
  compatibility and update the README.
- Never commit `engines/`, `results/`, `data/`, `books/` or model weights over a few MB (see `.gitignore`).
- Experiments go in their own git branch; `main` is the clean starter.
- Keep the README sections in sync when you change commands or options.

## Stages 5 and 6: Lichess and the official rating
Follow [docs/lichess.md](docs/lichess.md) step by step; it marks who does each step. Facts, checked
against the official sources on 2026-12-21:
- The BOT upgrade needs an account that has never played a game, and is irreversible.
- Engine assistance is allowed. Challenge games only: no pools, no tournaments, no UltraBullet.
- lichess-bot needs Python 3.11+ (this repo only 3.10+).
- At most 100 games a day against other bots; unlimited against humans.
- BOT ratings start at **3000** with a deviation of 500, so a new bot's rating is meaningless and falls
  for many games. Trust it only when `lichess_rating.py` says `established` (deviation under 110).
- Follow the Terms of Service (no sandbagging, aborting, boosting). Casual games while testing.
