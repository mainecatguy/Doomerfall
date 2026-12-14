"""One line per gun (and DRLA mod pack) and button from powder_review.py's raw logs.
usage: python tools/ammobullets/powder_summary.py <set>-*.out ...   (or a <set>.json)
Prints: shots held with Regular (105 tics) and Black Powder (140), shots from 3 Black Powder taps, the shortest and
longest Black Powder rest, ammo used, and flags for anything unusual."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import powder_review  # noqa: E402

res = []
for a in sys.argv[1:]:
    if a.endswith(".json"):
        res += json.load(open(a))["res"]
    else:
        res += powder_review.analyse(Path(a).read_text(errors="replace").splitlines())[1]
rows = {}
for r in res:
    rows.setdefault((r["i"], r["gun"], r["btn"]), {})[r["mode"]] = r  # a rerun of a config replaces the earlier one
for (i, gun, btn), m in sorted(rows.items()):
    reg, bh, bt = m.get("regularhold", {}), m.get("powderhold", {}), m.get("powdertap", {})
    n = lambda r: len(r.get("shots", []))
    cyc = bh.get("cycles", []) + bt.get("cycles", [])
    notes = sum((r.get("notes", []) for r in m.values()), [])
    flags = []
    if n(reg) and not cyc and (n(bh) or n(bt)): flags.append("NOPAUSE")
    if n(reg) and not n(bh): flags.append("NOFIRE")
    if n(reg) and n(bh) / 140 > n(reg) / 105 * 1.05: flags.append("FASTER")
    if bh.get("came") or bt.get("came"): flags.append(f"came{bh.get('came',0)+bt.get('came',0)}")
    if notes: flags.append("|".join(x.split()[1] for x in notes))
    if n(bt) not in (0, 3): flags.append(f"taps{n(bt)}")
    base = gun.split("+")[0]
    if bh.get("holding") and bh.get("holding") != base: flags.append("swapped:" + bh["holding"])
    if len(m) < 3: flags.append("INCOMPLETE")
    print(f"{i:3} {gun:44} {btn:4} reg {n(reg):3} bp {n(bh):3} tap {n(bt):2} cyc {min(cyc) if cyc else '-'}-{max(cyc) if cyc else '-'} "
          f"used {reg.get('used','?')}/{bh.get('used','?')}/{bt.get('used','?')} {' '.join(flags)}")
