# engines/

Local engine binaries live here and are **not committed** (see `.gitignore`).

    python scripts/get_stockfish.py

puts the official Stockfish build for your OS at `engines/stockfish.exe` (Windows) or
`engines/stockfish` (macOS/Linux), with its GPL-3.0 licence next to it.
Other UCI engines you want to test against can go here too (`run_match.py --stockfish engines/<binary>`).
