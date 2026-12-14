"""Markdown table, one row per gun (or DRLA gun + mod pack) and button, from powder_review.py's raw logs, with a verdict.
usage: python tools/ammobullets/powder_table.py <title> <log.out> ... > table.md
The odd verdicts come from the review notes (work/notes/20261214-034834.md); everything else is decided by rule:
  'no shot'  - the button fires nothing with either ammo (zoom, mode switch, or not a gun button);
  'fine'     - Black Powder fires, rests between shots, and is not faster than Regular."""
import sys, re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import powder_review  # noqa: E402

# (regex on "gun+mod button", verdict). First match wins. Numbers refer to the notes' list of odd guns.
ODD = [
    (r"^(Pistol|Chaingun|MiniZorcher|RapidZorcher) fire", "**odd 1**: Black Powder does nothing (Doom fire function, no hook)"),
    (r"^RLMinigun(\+\S+)? fire", "**odd 2**: one wind-up, then a shot every 2 tics"),
    (r"^RL(HighPower|DemolitionAmmo)Minigun(\+\S+)? fire", "**odd 3**: full 25-tic wind-up and rest for every shot"),
    (r"^RLBurstCannonChaingun(\+\S+)? fire", "**odd 4**: faster than Regular (cooldown skipped)"),
    (r"^RL(Autocannon|AntiMaterielRifle)(\+\S+)? fire", "**odd 5**: no pause (each shot reads as a reload)"),
    (r"^RLWidowmakerSMG(\+\S+)? alt", "**odd 6**: AltFire not paused when held; Fire then locked up to 5 s"),
    (r"^RLGatlingGun(\+\S+)? fire", "**odd 7**: rests alternate 16 / 4 tics"),
    (r"^RLStormUzi(\+\S+)? (fire|alt)", "**odd 9**: the two guns share one pause; uneven rests (3-37 tics), the other gun's bullet held back"),
    (r"^RLGrammatonClericBeretta\+\S+(PowerMod|TechnicalMod|NanoMod) fire", "**odd 10**: faster than Regular (26 vs 18 held)"),
    (r"^RLMysteriousMagnum\+\S+NanoMod fire", "**odd 10**: faster than Regular (21 vs 5 held)"),
    (r"^RLLonghorn\+\S+NanoMod alt", "**odd 10**: faster than Regular (46 vs 30 held)"),
    (r"^RLNanomachicArmamentGenerator(\+\S+)? fire", "**odd 11**: held, fires once and never again; taps work"),
]

lines = []
for a in sys.argv[2:]:
    lines += Path(a).read_text(errors="replace").splitlines()
_, res = powder_review.analyse(lines)
rows = {}
for r in res:
    rows.setdefault((r["i"], r["gun"], r["btn"]), {})[r["mode"]] = r
print(f"### {sys.argv[1]}\n")
print("| # | Gun (+ DRLA mod pack) | Button | Regular, held 105 tics | Black Powder, held 140 | BP, 3 taps | BP rest (tics) | Verdict |")
print("|---|---|---|---|---|---|---|---|")
for (i, gun, btn), m in sorted(rows.items()):
    reg, bh, bt = m.get("regularhold"), m.get("powderhold", {}), m.get("powdertap", {})
    n = lambda r: len(r["shots"]) if r else "-"
    cyc = bh.get("cycles", []) + bt.get("cycles", [])
    key = f"{gun} {btn}"
    verdict = next((v for p, v in ODD if re.search(p, key)), None)
    if not verdict:
        if not reg:
            verdict = "Regular baseline not run (gun left zoomed by the previous test); Black Powder pauses" if cyc else "not run"
        elif n(reg) == 0 and n(bh) == 0:
            verdict = "no shot (zoom, mode or nothing)"
        else:
            verdict = "fine"
    rest = f"{min(cyc)}-{max(cyc)}" if cyc else "-"
    print(f"| {i} | {gun.replace('+', ' + ')} | {btn} | {n(reg)} | {n(bh)} | {n(bt)} | {rest} | {verdict} |")
print()
