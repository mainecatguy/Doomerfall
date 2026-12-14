"""walk.py out|back TARGET_DF_X : legs of move_to along Doom x until the player's Daggerfall gps.x passes the target.
Prints one line per leg: Doom pos, gps, clock. Appends the same to walklog.txt."""
import json, re, subprocess, sys, time
import os
Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walkback_qa.py")   # the QA wrapper that loads walkback.zs
DF = r"D:\dev\DoomDaggerfall-loop\review\outdoorpacks-walkback\run\df.log"
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walklog.txt")

def q(*a):
    r = subprocess.run([sys.executable, Q, *a], capture_output=True, text=True)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return {"raw": r.stdout[-200:]}

def gps():
    last = None
    for line in open(DF, errors="replace"):
        m = re.search(r"sync engaged=\S+ nodraw=\S+ gps=(\d+),(\d+) pixel=(\d+),(\d+)", line)
        if m:
            last = tuple(int(x) for x in m.groups())
    return last

mode, target = sys.argv[1], int(sys.argv[2])
sign = 1 if mode == "out" else -1
stuck = 0
t0 = time.time()
while time.time() - t0 < 540:
    g = gps()
    if (mode == "out" and g[0] >= target) or (mode == "back" and g[0] <= target):
        break
    p = q("pos")
    seconds = 25
    q("move_to", str(p["x"] + sign * 7000), str(p["y"]), "100", str(seconds))
    time.sleep(seconds + 1)
    g2 = gps()
    p2 = q("pos")
    s = q("stats")
    moved = abs(g2[0] - g[0])
    line = f"{mode} doom=({p2['x']:.0f},{p2['y']:.0f}) map={p2.get('map')} gps={g2[0]},{g2[1]} pixel={g2[2]},{g2[3]} leg_df_x={g2[0]-g[0]} clock={s.get('time')} tic={p2.get('tic')}"
    print(line, flush=True)
    open(LOG, "a").write(line + "\n")
    if moved < 500:
        stuck += 1
        # sidestep north or south, alternating
        q("move_to", str(p2["x"]), str(p2["y"] + (1500 if stuck % 2 else -1500)), "100", "8")
        time.sleep(9)
        if stuck > 6:
            print("STUCK", flush=True)
            break
    else:
        stuck = 0
print("done", gps(), flush=True)
