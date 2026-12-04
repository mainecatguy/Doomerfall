"""Paired test of the Jumping 75 perk, no fall damage: runs a play folder like run_jump_test.py, with fall75_probe.zs,
and checks its FALL75TEST lines: from one deadly height (the fall curve gives more than the player's health),
  - at Jumping 75 the player takes no falling damage and keeps their HP;
  - at Jumping 74 the damage is the curve's (5 HP per metre past 1.5 jump heights) and the player dies.
It also prints Daggerfall's death lines from df.log.

usage: run_fall75_test.py <play folder> <run dir>      (the run folder is deleted and recreated)"""
import os, re, sys
import run_jump_test


def main():
    play, run = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    run_jump_test.launch(play, run, "fall75_probe.zs", "DoomerfallFall75Test", 120)
    drops, done = {}, False
    for name in ("log-console-log.txt", "console.log", "uz.log", "df.log"):
        p = os.path.join(run, name)
        if not os.path.exists(p):
            continue
        for l in open(p, errors="replace"):
            if re.search(r"FALL75TEST|DFJUMP land|FATAL|Script error", l) or (name == "df.log" and re.search(r"(?i)death|died", l)):
                print(name, ":", l.rstrip())
            if name in ("log-console-log.txt", "console.log"):
                m = re.search(r"FALL75TEST drop level=(\d+) fell=([\d.]+) safe=([\d.]+) curve=(\d+) falldamage=(\d+) hp=(-?\d+)->(-?\d+) dead=(\d)", l)
                if m:
                    drops[int(m.group(1))] = (float(m.group(2)), float(m.group(3))) + tuple(int(g) for g in m.groups()[3:])
                done = done or "FALL75TEST done" in l
    fails = [] if done else ["the probe did not finish"]
    for level in (75, 74):
        if level not in drops:
            fails.append(f"no drop at {level}")
            continue
        fell, safe, curve, dmg, hp0, hp1, dead = drops[level]
        rule = int(5 * ((fell - safe) / 30))
        if curve != rule or rule < hp0:
            fails.append(f"at {level}: fell {fell}, safe {safe}, curve {curve}, rule {rule}, HP {hp0}: not a deadly height")
        if level == 75 and (dmg != 0 or hp1 != hp0 or dead):
            fails.append(f"at 75: damage {dmg}, HP {hp0}->{hp1}, want none")
        if level == 74 and (dmg != rule or hp1 > 0 or not dead):
            fails.append(f"at 74: damage {dmg} (curve {rule}), HP {hp0}->{hp1}, want death")
    for f in fails:
        print("FAIL", f)
    print("FALL75 TEST", "PASS" if not fails else "FAIL")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
