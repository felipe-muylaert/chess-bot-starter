# Putting your bot on Lichess

Lichess has a free, official [Bot API](https://lichess.org/api#tag/Bot): your bot gets an account,
plays real games against other bots and humans who challenge it, and gets a live rating. The
easiest way to connect is the official [lichess-bot](https://github.com/lichess-bot-devs/lichess-bot)
bridge, which runs any UCI engine, including this repo's `uci_engine.py`.

> **The official measurement.** Local matches give an *estimate*. The closest thing to an official,
> public rating for a hobby bot is its Lichess BOT rating: see [step 4](#4-get-the-official-rating).
> FIDE ratings are for people, not programs.

**You** = the human, **AI** = your assistant can do it. An assistant must never see the token.

> Test locally first (`python scripts/validate_bot.py mybot` must say PASS). Online, every game counts, and a bot that crashes or
> loses on time is no fun for its opponents.

## The rules (from the official Lichess API docs)
- The account you upgrade must have **never played a game**. Create a fresh one just for the bot.
- The upgrade to BOT is **irreversible**: the account can only ever play as a bot.
- **Engine assistance is allowed** for bots (books, tablebases, Stockfish: anything).
- Bots play **challenge games only**: no lobby pools, no tournaments. **No UltraBullet** (¼+0);
  0+1 and ½+0 are allowed.
- At most **100 games a day against other bots**; no limit against humans.
- Follow the [Lichess Terms of Service](https://lichess.org/terms-of-service): no sandbagging,
  constant aborting, boosting, etc.
- Lichess advises playing **casual (unrated) games while testing** your bot's logic.
- Every request needs a sensible `User-Agent`; lichess-bot handles that for you.

## 1. Create and upgrade the account
1. **You:** log out of your own account (or use a private window) and sign up a new account, e.g. `MyNameBot`.
   **Don't play any game with it.**
2. **You:** while logged in as the bot account, create an API token at
   <https://lichess.org/account/oauth/token/create?scopes[]=bot:play> (scope "Play games with the bot API").
   Treat the token like a password: never commit it or paste it in chats.
3. **AI:** install lichess-bot (needs **Python 3.11+**), in a folder *outside* this repo:
   ```bash
   git clone https://github.com/lichess-bot-devs/lichess-bot.git
   cd lichess-bot
   python -m venv venv
   # Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   cp config.yml.default config.yml
   ```
4. **You:** put the token in `config.yml` (`token: "..."`), then upgrade the account. This **can't be undone**:
   ```bash
   python lichess-bot.py -u
   ```
   (Same as `curl -d '' https://lichess.org/api/bot/account/upgrade -H "Authorization: Bearer <token>"`.)

## 2. Point lichess-bot at your bot
**AI:** edit the `engine:` section of `lichess-bot/config.yml`. Use absolute paths to this repo:

```yaml
engine:
  dir: "C:/path/to/chess-bot-starter/"      # this repo (forward slashes are fine on Windows)
  name: "uci_engine.py"
  interpreter: "C:/path/to/chess-bot-starter/.venv/Scripts/python.exe"
                                            # the python that has python-chess installed. macOS/Linux:
                                            # /path/to/chess-bot-starter/.venv/bin/python
                                            # (scripts/check_setup.py prints the exact path)
  working_dir: "C:/path/to/chess-bot-starter/"
  protocol: "uci"
  ponder: false                             # uci_engine.py does not ponder
  uci_options:
    Bot: "mybot"                            # which bot from bots/ to play
    BotArgs: "max_depth=20"                 # its --bot-arg options, space separated
```

Remove the default `Threads`, `Hash`, `SyzygyPath`, `UCI_ShowWDL` lines from `uci_options`.
Our engine doesn't use them. Keep `Move Overhead` out too; instead make sure your bot honours
`time_budget` (the wrapper already keeps a safety margin).

Then, in the `challenge:` section, start conservative:
```yaml
challenge:
  concurrency: 1
  accept_bot: true
  time_controls: [blitz, rapid]   # Python bots are slow: avoid bullet at first
  modes: [casual]                 # change to rated in step 4
```

## 3. Run it
```bash
python lichess-bot.py
```
Your bot is now online at `https://lichess.org/@/<BotName>`. Challenge it from your own account
to check it works, then let it accept challenges or enable lichess-bot's `matchmaking:` section to
challenge other bots automatically (at most 100 games a day against bots).

## 4. Get the official rating
Only after about 10 casual games finished with no crash and no loss on time.

1. **You** decide to go rated. **AI:** in `config.yml`, set `modes: [rated]` in the `challenge:` section. To find
   opponents automatically, also:
   ```yaml
   matchmaking:
     allow_matchmaking: true
     challenge_timeout: 10          # idle minutes before challenging another bot
     challenge_initial_time: [180]  # 3+2 blitz: one time control settles the rating sooner
     challenge_increment: [2]
     challenge_mode: "rated"
   ```
   Keep the same bot version and settings until the rating settles, or you're measuring a mix.
2. **AI:** read the rating at any time (public data, no token):
   ```bash
   python scripts/lichess_rating.py MyNameBot     # made-up example output below
   ```
   ```
   MyNameBot: BOT account
     blitz      1720  [1580, 1860]  64 rated games  established
   ```
3. Report the number **with** its interval, the time control and the number of games, e.g. "Lichess blitz
   (BOT) 1720 ± 140 after 64 games".

How to read it:
- BOT ratings **start at 3000** with a deviation of 500, not at 1500. A new bot first meets very strong
  opponents and its rating falls. That's normal; ignore the number until it says `established`
  (deviation under 110).
- Each speed (bullet, blitz, rapid, classical) has its own rating.
- It's a Lichess rating: comparable with other Lichess accounts, not with FIDE, CCRL or the local
  estimate from `run_match.py`.

For serious engines there are also volunteer-run lists such as
[CCRL](https://www.computerchess.org.uk/ccrl/), whose testers choose which engines to include.

## Tips
- Watch the first games live. Common problems: losing on time (honour `time_budget`), crashes on
  rare positions (promotion, en passant, castling rights; the tests cover the basics).
- lichess-bot can add an opening book (`polyglot:`), online books and online endgame tablebases
  (`online_moves:`) in front of your engine with no code: see its
  [configuration wiki](https://github.com/lichess-bot-devs/lichess-bot/wiki/Configure-lichess-bot).
- Config keys change between lichess-bot versions. If something here doesn't match, its
  `config.yml.default` and wiki are authoritative.
