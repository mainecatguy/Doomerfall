"""One line per gun and button from powder_review.py's <set>.json: shots held (Regular, Black Powder), taps, pause cycles.
usage: python tools/ammobullets/powder_summary.py <work>/drla.json"""
import json, sys

d = json.load(open(sys.argv[1]))
rows = {}
for r in d["res"]:
    rows.setdefault((r["i"], r["gun"], r["btn"]), {})[r["mode"]] = r
for (i, gun, btn), m in sorted(rows.items()):
    reg, bh, bt = m.get("regularhold", {}), m.get("powderhold", {}), m.get("powdertap", {})
    n = lambda r: len(r.get("shots", []))
    cyc = bh.get("cycles", []) + bt.get("cycles", [])
    notes = sum((r.get("notes", []) for r in m.values()), [])
    flags = []
    if n(reg) and not cyc and (n(bh) or n(bt)): flags.append("NOPAUSE")
    if n(reg) and not n(bh): flags.append("NOFIRE")
    if bh.get("came") or bt.get("came"): flags.append(f"came{bh.get('came',0)+bt.get('came',0)}")
    if bh.get("held") or bt.get("held"): flags.append(f"held{bh.get('held',0)+bt.get('held',0)}")
    if notes: flags.append("|".join(x.split()[1] for x in notes))
    if n(bt) not in (0, 3): flags.append(f"taps{n(bt)}")
    if bh.get("holding") and bh.get("holding") != gun: flags.append("swapped:" + bh["holding"])
    print(f"{i:3} {gun:30} {btn:4} reg {n(reg):3} bp {n(bh):3} tap {n(bt)} cyc {min(cyc) if cyc else '-'}-{max(cyc) if cyc else '-'} "
          f"used {reg.get('used','?')}/{bh.get('used','?')}/{bt.get('used','?')} {' '.join(flags)}")
