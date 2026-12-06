"""tools/outdoor_packs/outdoor_packs.py (or, with "rest" first, tools/rest_ambush/rest_ambush.py), unchanged, but on
its own folder review\\encounter-seeds-live (review\\encounter-seeds-rest), so their demos stay as they are. Same
commands as the tool. Used to see the seeded encounter roll and the cell-based spots in real paired sessions.
"""
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
rest = len(sys.argv) > 1 and sys.argv[1] == "rest"
if rest:
    del sys.argv[1]
SOURCE = TOOLS / ("rest_ambush/rest_ambush.py" if rest else "outdoor_packs/outdoor_packs.py")
text = SOURCE.read_text()
old = r'review\rest-ambush"' if rest else r'review\outdoor-packs"'
new = r'review\encounter-seeds-rest"' if rest else r'review\encounter-seeds-live"'
if old not in text:
    sys.exit(SOURCE.name + " no longer names its review folder as expected")
code = compile(text.replace(old, new), str(SOURCE), "exec")
exec(code, {"__file__": str(SOURCE), "__name__": "__main__"})
