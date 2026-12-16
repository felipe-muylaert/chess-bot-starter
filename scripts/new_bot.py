"""Create a new bot from the template.

  python scripts/new_bot.py mybot

Creates bots/mybot.py with class MybotBot and name "mybot". It is registered
automatically, so right away you can run:

  python run_match.py --bot mybot --opponent random
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    name = sys.argv[1].lower()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        sys.exit("Bot name: lowercase letters, digits and _ only, starting with a letter.")
    target = ROOT / "bots" / f"{name}.py"
    if target.exists():
        sys.exit(f"{target} already exists.")
    sys.path.insert(0, str(ROOT))
    from bots import BOTS
    if name in BOTS:
        sys.exit(f"A bot named {name!r} already exists ({BOTS[name].__module__}).")

    src = (ROOT / "bots" / "_template.py").read_text(encoding="utf-8")
    class_name = "".join(part.capitalize() for part in name.split("_")) + "Bot"
    src = src.replace("class TemplateBot(Bot):", f"class {class_name}(Bot):")
    src = src.replace('name = "template"  # <- unique, lowercase; used as --bot template',
                      f'name = "{name}"')
    src = re.sub(r'^""".*?"""', f'"""{name}: describe your bot here (first line shows in --list)."""',
                 src, count=1, flags=re.S)
    target.write_text(src, encoding="utf-8")
    print(f"Created {target.relative_to(ROOT)}  (class {class_name}, name '{name}')")
    print(f"Edit choose_move(), then:  python run_match.py --bot {name} --opponent random --games 10")


if __name__ == "__main__":
    main()
