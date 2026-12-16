#!/usr/bin/env sh
# UCI wrapper for tools that need one executable (GUIs, fastchess, lichess-bot).
# Add arguments to choose the bot, e.g. --bot mybot --bot-arg depth=4
exec python3 "$(dirname "$0")/uci_engine.py" "$@"
