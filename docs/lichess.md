# Putting your bot on Lichess

Lichess has a free, official [Bot API](https://lichess.org/api#tag/Bot): your bot gets an account,
plays real games against other bots and humans who challenge it, and gets a live rating. The
easiest way to connect is the official [lichess-bot](https://github.com/lichess-bot-devs/lichess-bot)
bridge, which runs any UCI engine, including this repo's `uci_engine.py`.

> Test locally first (`run_match.py`). Online, every game counts, and a bot that crashes or
> loses on time is no fun for its opponents.

## The rules (from the official Lichess API docs)
- The account you upgrade must have **never played a game**. Create a fresh one just for the bot.
- The upgrade to BOT is **irreversible**: the account can only ever play as a bot.
- **Engine assistance is allowed** for bots (books, tablebases, Stockfish: anything).
- Bots play **challenge games only**: no lobby pools, no tournaments. **No UltraBullet** (¼+0);
  0+1 and ½+0 are allowed.
- Follow the [Lichess Terms of Service](https://lichess.org/terms-of-service): no sandbagging,
  constant aborting, boosting, etc.
- Lichess advises playing **casual (unrated) games while testing** your bot's logic.
- Every request needs a sensible `User-Agent`; lichess-bot handles that for you.

## 1. Create and upgrade the account
1. Log out of your own account (or use a private window) and sign up a new account, e.g. `MyNameBot`.
   **Don't play any game with it.**
2. While logged in as the bot account, create an API token at
   <https://lichess.org/account/oauth/token/create?scopes[]=bot:play> (scope "Play games with the bot API").
   Treat the token like a password: never commit it or paste it in chats.
3. Install lichess-bot (Python 3.9+):
   ```bash
   git clone https://github.com/lichess-bot-devs/lichess-bot.git
   cd lichess-bot
   python -m venv venv
   # Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   pip install chess          # python-chess, needed by OUR engine too if it runs in this venv
   cp config.yml.default config.yml
   ```
4. Put the token in `config.yml` (`token: "..."`), then upgrade the account:
   ```bash
   python lichess-bot.py -u
   ```
   (Same as `curl -d '' https://lichess.org/api/bot/account/upgrade -H "Authorization: Bearer <token>"`.)

## 2. Point lichess-bot at your bot
Edit the `engine:` section of `lichess-bot/config.yml`. Use absolute paths to this repo:

```yaml
engine:
  dir: "C:/path/to/chess-bot-starter/"      # this repo (forward slashes are fine on Windows)
  name: "uci_engine.py"
  interpreter: "python"                     # the python that has python-chess installed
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
  modes: [casual]                 # add "rated" once it's stable
```

## 3. Run it
```bash
python lichess-bot.py
```
Your bot is now online at `https://lichess.org/@/<BotName>`. Challenge it from your own account
to check it works, then let it accept challenges or enable lichess-bot's `matchmaking:` section to
challenge other bots automatically (Lichess limits bots to a number of bot-vs-bot games per day;
see the lichess-bot wiki).

## Tips
- Watch the first games live. Common problems: losing on time (honour `time_budget`), crashes on
  rare positions (promotion, en passant, castling rights; the tests cover the basics).
- lichess-bot can add an opening book (`polyglot:`), online books and online endgame tablebases
  (`online_moves:`) in front of your engine with no code: see its
  [configuration wiki](https://github.com/lichess-bot-devs/lichess-bot/wiki/Configure-lichess-bot).
- The bot's rating starts at 1500 with high uncertainty and settles after a few dozen games.
- Config keys change between lichess-bot versions. If something here doesn't match, its
  `config.yml.default` and wiki are authoritative.
