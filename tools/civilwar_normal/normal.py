"""Civil War armies are normal enemies (owner, 2026-12-10): a real paired run in Privateer's Hold's Civil War.

usage: normal.py <play folder> [run] [--area N]
A real New Game arrival in Privateer's Hold (it rolls a Civil War) with Daggerfall and Doom together, through
tools/fixed_drops/paired.py's runner and the harness normal.zs. Passes when both armies damage each other and at least
one monster of each army targets the player without the player having hurt it (the player never fires).
Wrap the whole script in quiet_run.py. Output goes to <play folder>/../civilwar-normal-run.
"""
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fixed_drops"))
import paired  # noqa: E402


def make_harness(out, name):
    text = (HERE / "normal.zs").read_text()
    text = text.replace('Printf("CN', 'Printf("PDCN').replace('"PDCNDONE', '"PDDONE')
    harness = out / f"normal-{name}.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "CNHarness" }\n')
    return harness


def check(out, name):
    text = (out / f"result-{name}.txt").read_text()
    uz = (out / f"{name}-uz.log").read_text(errors="replace") if (out / f"{name}-uz.log").exists() else ""
    for line in re.findall(r"^.*DDWAR civil war.*$", uz + "\n" + (out / f"log-{name}.txt").read_text(errors="replace"), re.M)[:2]:
        print(line)
    armies = {a: list(map(int, g)) for a, *g in re.findall(
        r"^PDCNARMY (\w) monsters (\d+) died (\d+) damage-to-other-army (\d+) targeted-player (\d+) saw (\d+) heard (\d+) hurt-by-player-first (\d+)$", text, re.M)}
    ok = text.startswith("result: passed") and len(armies) == 2
    for a, (n, died, cross, targeted, saw, heard, hurt) in sorted(armies.items()):
        verdict = []
        if cross <= 0:
            verdict.append("FAIL never damaged the other army")
        if targeted - hurt <= 0:
            verdict.append("FAIL no monster targeted the player unprovoked")
        ok &= not verdict
        print(f"army {a}: {n} monsters, {died} died, {cross} damage to the other army, {targeted} targeted the player "
              f"({saw} seeing them, {heard} by hearing, {hurt} hurt by the player first): {'; '.join(verdict) or 'ok'}")
    print("CIVIL WAR NORMAL ENEMIES", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    play = Path(sys.argv[1]).resolve()
    out = play.parent / "civilwar-normal-run"
    out.mkdir(exist_ok=True)
    area = int(sys.argv[sys.argv.index("--area") + 1]) if "--area" in sys.argv else 10
    paired.make_harness = make_harness
    paired.TIMEOUT = 300
    if "check" not in sys.argv[2:]:
        paired.run(play, out, "fresh", area)
    check(out, "fresh")
