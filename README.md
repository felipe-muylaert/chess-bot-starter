# Chess Bot Starter

Write a chess bot by implementing **one Python method**, measure how strong it is against
Stockfish on your own machine, and (when you're ready) put it online on Lichess.

```python
class MyBot(Bot):
    name = "mybot"

    def choose_move(self, board: chess.Board) -> chess.Move:
        ...  # your idea here
```

Everything else is already done for you: a match runner with Elo estimates, three reference bots
to beat, a UCI wrapper so any chess GUI or Lichess can run your bot, and tests that check every
bot automatically.

## Using an AI tool? Start here
Open this folder in Claude Code, Codex, Cursor, Copilot, Gemini CLI… and paste:

> Read AGENTS.md and take me through it from stage 1. Run each stage's check, show me the output, and
> ask me before downloading anything. Then ask me what kind of chess bot I want to build.

[AGENTS.md](AGENTS.md) tells the assistant what to install, how to test and validate, how to measure
strength honestly, and how to get an official rating later. More prompts are
[at the bottom](#working-with-an-ai-assistant).

| Question | Command |
|---|---|
| Is my computer ready? | `python scripts/check_setup.py` |
| Does everything work? | `python -m pytest -q` |
| Is my bot correct? | `python scripts/validate_bot.py mybot` |
| How strong is it? (estimate) | `python run_match.py --bot mybot --bot-time 0.3 --opponent alphabeta --games 40` |
| What's its official rating? | [docs/lichess.md](docs/lichess.md), then `python scripts/lichess_rating.py MyNameBot` |

---

## Contents
1. [Quick start (5 minutes)](#1-quick-start-5-minutes)
2. [Make your own bot](#2-make-your-own-bot)
3. [Measure its strength](#3-measure-its-strength)
4. [The included bots](#4-the-included-bots)
5. [Use your bot in chess GUIs and testers](#5-use-your-bot-in-chess-guis-and-testers)
6. [Play online on Lichess](#6-play-online-on-lichess)
7. [Ideas to try](#7-ideas-to-try)
8. [Project layout](#8-project-layout)
9. [Troubleshooting](#9-troubleshooting)
10. [Working with an AI assistant](#working-with-an-ai-assistant)

---

## 1. Quick start (5 minutes)

You need **Python 3.10+** and git.

```bash
git clone https://github.com/felipe-muylaert/chess-bot-starter.git
cd chess-bot-starter
python -m venv .venv                           # then activate it:
                                               #   Windows:     .venv\Scripts\Activate.ps1
                                               #   macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt      # python-chess + pytest
python scripts/get_stockfish.py                # downloads official Stockfish (~80 MB) into engines/
python scripts/check_setup.py                  # everything in place? prints a fix if not
python -m pytest -q                            # every bot passes the checks
python run_match.py --list                     # see the available bots
python run_match.py --bot greedy --opponent random --games 10
python run_match.py --bot alphabeta --bot-time 0.3 --opponent stockfish --elo 1320 --games 10
```

On Windows use `py` instead of `python` if `python` isn't found. On macOS/Linux you may need `python3`.

Stockfish is not stored in the repo (it's ~100 MB and GPL-licensed). `get_stockfish.py`
fetches the official build for your OS from
[github.com/official-stockfish/Stockfish/releases](https://github.com/official-stockfish/Stockfish/releases).
If you'd rather do it by hand, put the binary at `engines/stockfish.exe` (Windows) or
`engines/stockfish` (macOS/Linux).

---

## 2. Make your own bot

### Step 1: create it
```bash
python scripts/new_bot.py mybot
```
This copies [bots/_template.py](bots/_template.py) to `bots/mybot.py`. Any file in `bots/` that
defines a `Bot` subclass with a `name` is **registered automatically**, so there's no list to edit.

### Step 2: write `choose_move`
```python
import chess
from .base import Bot

class MybotBot(Bot):
    name = "mybot"

    def __init__(self, seed=None, **options):
        super().__init__(seed=seed, **options)
        self.depth = options.get("depth", 2)        # from --bot-arg depth=3

    def new_game(self):
        pass                                        # reset per-game state

    def choose_move(self, board: chess.Board) -> chess.Move:
        # board.turn        -> whose move it is (chess.WHITE / chess.BLACK)
        # board.legal_moves -> all legal moves
        # board.push(m) / board.pop() -> try a move and undo it
        # self.time_budget  -> seconds you may spend on this move (None = no limit)
        return next(iter(board.legal_moves))
```

### Step 3: test and play it
```bash
python -m pytest -q                                          # the whole repo still works
python scripts/validate_bot.py mybot                         # legal? no crash? on time? UCI? PASS/FAIL
python run_match.py --bot mybot --opponent random --games 20  # beats random?
python run_match.py --bot mybot --opponent greedy --games 40  # beats the beginner?
python run_match.py --bot mybot --bot-time 0.5 --opponent alphabeta --games 40
```

### The rules your bot must follow
| Rule | Why |
|---|---|
| Return a **legal** `chess.Move` for `board.turn` | An illegal move stops the match with an error |
| Leave the board as you found it (`push` → `pop`, or work on `board.copy()`) | The harness passes you a copy anyway, but GUIs/lichess don't forgive |
| Respect `self.time_budget` when it is set | Online games are on a clock. Running out of time loses the game |
| Be deterministic given `seed` if you use randomness | So a match can be replayed and compared fairly |
| Keep heavy imports (torch, numpy…) inside your bot file | Other people's bots shouldn't need your dependencies |

The [python-chess docs](https://python-chess.readthedocs.io/) cover everything `board` can do:
`board.is_capture(m)`, `board.gives_check(m)`, `board.is_checkmate()`, `board.piece_map()`,
`board.attackers(color, square)`, and more.

---

## 3. Measure its strength

### Reading the output
```
alphabeta vs stockfish-elo1320: 40 games
=== summary ===
stockfish-elo1320    W/D/L 22/6/12  score 0.62  Elo diff +88 [+2, +180]  -> your bot ~1408 [1322, 1500]
```
* **score**: points per game (win 1, draw ½, loss 0).
* **Elo diff**: how much stronger (+) or weaker (−) your bot is than this opponent, with a 95% interval.
* **your bot ~1408**: Stockfish's `UCI_Elo` plus the difference. It's a rough rating, useful for comparing your own versions with each other. It doesn't equal a Lichess or FIDE rating.

### Choosing the opponent
| Your bot is… | Use |
|---|---|
| very weak | `--opponent random`, then `--opponent greedy` |
| below ~1300 | `--opponent stockfish --skill 0 2 4` (Stockfish "Skill Level" 0–20) |
| 1300+ | `--opponent stockfish --elo 1320 1500 1800` (`UCI_Elo`, 1320–3190) |
| comparing two of your versions | `--bot mybot --bot-arg depth=3 --opponent mybot --opponent-arg depth=2` |

Pick opponents where you score **between 20% and 80%**. All wins or all losses tell you almost nothing.

### How many games?
| Games | 95% interval (roughly) | Good for |
|---|---|---|
| 10 | ± 200 Elo | "does it run / is it wildly better" |
| 50 | ± 100 Elo | big changes |
| 200 | ± 50 Elo | normal development |
| 1000+ | ± 20 Elo | small tweaks (use fastchess, see §5) |

### Fair comparisons
* Games are played **in pairs**: the same random opening (`--opening-plies 4`) is played twice with
  colours swapped, so opening luck cancels out.
* Keep `--seed`, `--games`, `--bot-time` and `--movetime` the same when comparing versions.
* Give your bot a clock with `--bot-time 0.5` (seconds per move). Without it, `time_budget` is `None`.
* Games are saved to `results/games.pgn`. Open them in any GUI, or paste them at
  [lichess.org/paste](https://lichess.org/paste) to replay and analyse your bot's mistakes.

---

## 4. The included bots

| Bot | What it does | Rough strength* |
|---|---|---|
| `random` | Random legal move | the floor |
| `greedy` | 2-ply material count: plays mate-in-1, doesn't hang pieces one move deep | below Stockfish's weakest setting (1/0/9 vs Skill 0) |
| `alphabeta` | Negamax + alpha-beta + quiescence + piece-square tables, iterative deepening on a clock | ~1450–1550 vs Stockfish `UCI_Elo` at 0.3 s/move (7/0/3 vs 1320, 4/0/6 vs 1600) |

\* Measured with only 10 games per level on one laptop (Stockfish at 0.05 s/move), so treat these as ballpark figures. The intervals are about ±200 Elo. Python search reaches depth ~3 at ~24k nodes/s.

[bots/alphabeta_bot.py](bots/alphabeta_bot.py) is short and commented, and reading it is the
fastest way to learn how classical engines work.

---

## 5. Use your bot in chess GUIs and testers

[uci_engine.py](uci_engine.py) turns any bot into a **UCI engine**, the standard protocol every
chess program speaks.

```bash
python uci_engine.py --bot mybot --bot-arg depth=3
```

Programs that need a single executable can use the wrappers:
* Windows: `uci_engine.bat`
* macOS/Linux: `uci_engine.sh` (`chmod +x uci_engine.sh` if needed)

You can pick the bot inside the GUI through two UCI options: `Bot` (a dropdown) and `BotArgs`
(e.g. `depth=4`).

**Play against it yourself:** add `uci_engine.bat`/`.sh` as an engine in
[Cute Chess](https://cutechess.com/), [Arena](http://www.playwitharena.de/) or
[En Croissant](https://encroissant.org/).

**Thousands of fast games:** [fastchess](https://github.com/Disservin/fastchess) runs games in
parallel with proper statistics (including SPRT, the "is version B better than A?" test engine
developers use):
```bash
fastchess -engine cmd=./uci_engine.sh args="--bot mybot" name=mybot \
          -engine cmd=engines/stockfish name=sf option.UCI_LimitStrength=true option.UCI_Elo=1500 \
          -each tc=10+0.1 -rounds 200 -repeat -concurrency 4
```

---

## 6. Play online on Lichess

Lichess lets bots play real, rated games through its free
[Bot API](https://lichess.org/api#tag/Bot). The step-by-step guide is in [docs/lichess.md](docs/lichess.md).
The rules in short:

* You need a **new account that has never played a game**. Upgrading it to a BOT account **can't be undone**.
* Engine assistance is allowed for BOT accounts (opening books, tablebases, anything).
* Bots play **challenge games only** (no lobby, no tournaments) and **no UltraBullet**.
* Follow the Lichess Terms of Service: no sandbagging, constant aborting or rating boosting. Play
  **casual** games while you are still testing.
* This is also how you get an **official, public rating**. It starts at 3000 for every bot and takes
  many games to settle; `python scripts/lichess_rating.py <account>` says when it can be trusted.

---

## 7. Ideas to try

Rough order, from easy wins to research projects:

1. **Better move ordering**: killer moves, history heuristic. More pruning means deeper search.
2. **Transposition table**: cache positions already searched (`board._transposition_key()` or
   `chess.polyglot.zobrist_hash`).
3. **Null-move pruning, late-move reductions**: the big search speed-ups.
4. **Smarter evaluation**: pawn structure, king safety, mobility, passed pawns.
5. **Opening book**: precomputed moves for the first plies (`chess.polyglot` reads `.bin` books).
6. **Endgame tablebases**: perfect play with ≤ 7 pieces (`chess.syzygy`, or the Lichess tablebase API).
7. **Learned evaluation**: train a small neural net on
   [Lichess's evaluated positions](https://database.lichess.org/#evals) and plug it into `evaluate()`.
8. **Learned policy**: a network that predicts the move directly (train on the
   [Lichess game database](https://database.lichess.org/)), possibly combined with search.
9. **Speed**: Python is slow (~10–30k nodes/s). If search depth is your bottleneck, port the hot
   loop to Rust/C++ and keep the same UCI interface.

Put experiments in **their own git branch** so `main` stays a clean starting point.

---

## 8. Project layout

```
bots/
  base.py            the Bot contract (read this first)
  __init__.py        auto-registry: BOTS, make_bot(), parse_bot_args()
  _template.py       copied by scripts/new_bot.py (not registered itself)
  random_bot.py      baseline: random
  greedy_bot.py      baseline: 2-ply material
  alphabeta_bot.py   baseline: classical search engine
run_match.py         matches + Elo estimate + PGN output
uci_engine.py        any bot as a UCI engine (+ .bat / .sh wrappers)
scripts/
  get_stockfish.py   download official Stockfish into engines/
  new_bot.py         create bots/<name>.py from the template
  check_setup.py     is this machine ready? prints fixes
  validate_bot.py    is this bot correct? PASS / FAIL
  lichess_rating.py  read a bot's public Lichess rating
tests/test_bots.py   automatic checks for every registered bot
docs/lichess.md      going online and getting the official rating
AGENTS.md            instructions for AI assistants (CLAUDE.md, GEMINI.md and Copilot point to it)
engines/  results/   local only (git-ignored)
```

---

## 9. Troubleshooting

First run `python scripts/check_setup.py`; it prints the fix for most of these.

| Problem | Fix |
|---|---|
| `Stockfish not found` | `python scripts/get_stockfish.py`, or pass `--stockfish path/to/binary` |
| macOS: "cannot be opened because the developer cannot be verified" | `xattr -d com.apple.quarantine engines/stockfish` |
| PowerShell: "running scripts is disabled" when activating `.venv` | Skip activation and use `.venv\Scripts\python.exe` instead of `python` |
| `python` not found (Windows) | Use `py`, or reinstall Python with "Add to PATH" ticked |
| `ModuleNotFoundError: chess` | `python -m pip install -r requirements.txt` (same `python` you run with) |
| My bot doesn't show in `--list` | File name must not start with `_`; class must subclass `Bot` and set a unique `name` |
| Bot loses on time online | Honour `self.time_budget`; check `ms/move max` in the match summary |
| Results jump around between runs | Too few games, see the table in §3 |

---

## Working with an AI assistant

The repo is set up so an assistant can be productive immediately: [AGENTS.md](AGENTS.md) (and
`CLAUDE.md`, which imports it) explains the contract, the conventions and the exact commands to
verify a change. Prompts that work well:

* *"Read AGENTS.md. Create a new bot called `tactician` that extends the alphabeta bot with a
  transposition table and killer moves. Show me it beats `alphabeta` over 100 games at 0.3 s/move."*
* *"Read AGENTS.md. Add pawn-structure terms (doubled, isolated, passed pawns) to a copy of the
  alphabeta evaluation as a new bot, and measure it against the original."*
* *"Read AGENTS.md and docs/lichess.md. Walk me through putting `mybot` online on Lichess,
  casual games only."*
* *"My bot has played 60 rated games. Read its rating with scripts/lichess_rating.py and tell me what it
  means and how sure we can be."*

---

## License
[MIT](LICENSE): use, change and share this code freely, just keep the notice.

Two tools it works with are installed separately and have their own licence, GPL-3.0:
[python-chess](https://github.com/niklasf/python-chess) and
[Stockfish](https://github.com/official-stockfish/Stockfish). That only matters if you
distribute a package that includes them: such a bundle must follow the GPL.
