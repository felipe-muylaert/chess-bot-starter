@echo off
rem UCI wrapper for tools that need one executable (GUIs, fastchess, lichess-bot).
rem Edit the arguments below to choose the bot, e.g. --bot mybot --bot-arg depth=4
python "%~dp0uci_engine.py" %*
