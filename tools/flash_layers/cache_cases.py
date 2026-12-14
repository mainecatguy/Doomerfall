"""The gun drawing cache's damage, sharing and clean-up cases (guncache 01), after gunflash 05's review cases.

usage: python cache_cases.py EXE REFDIR RUNROOT [gun=NAME] [CASE ...]
  EXE      uzdoom.exe to test
  REFDIR   flash_check.py --keep's references (e.g. D:\\dev\\DoomDaggerfall-build\\guncache-ref); only GUN is used
  RUNROOT  a folder for the runs (each case gets RUNROOT\\<case>, with its own cache folder and config)
Each case damages or prepares the cache folder, runs the game's flash test on GUN (every firing frame x 10 ammos x 9
looks against the Python), and checks the PASS line and what became of the files. Prints one line per case."""
import os, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
GUN = next((a[4:] for a in sys.argv if a.startswith("gun=")), "RLCombatShotgun")	# gun=NAME for another (two .ddfl entries or more)
M64 = (1 << 64) - 1


def rotl(x, r): return ((x << r) | (x >> (64 - r))) & M64


def fmix(h):
    h ^= h >> 33; h = (h * 0xFF51AFD7ED558CCD) & M64; h ^= h >> 33; h = (h * 0xC4CEB9FE1A85EC53) & M64
    return h ^ (h >> 33)


def hash_bytes(data, seed=(0, 0)):
    """ddtint::HashBytes (dd_tint_core.cpp), for building test entries the game accepts."""
    n = len(data)
    a = seed[0] ^ ((n * 0x9E3779B97F4A7C15) & M64); b = seed[1] ^ 0xC2B2AE3D27D4EB4F

    def step(x, y):
        nonlocal a, b
        a = (rotl(((a ^ x) * 0x87C37B91114253D5) & M64, 31) + b) & M64
        b = (rotl(((b ^ y) * 0x4CF5AD432745937F) & M64, 33) + a) & M64
    i = 0
    while i + 16 <= n:
        x, y = struct.unpack_from("<QQ", data, i); step(x, y); i += 16
    x, y = struct.unpack("<QQ", data[i:].ljust(16, b"\0")); step(x, y)
    a = fmix(a ^ rotl(b, 17)); b = fmix(b ^ a)
    return a, b


def read_cache(path):
    """[(head bytes, check bytes, value bytes, offset of value)], version bytes; stops at the first bad entry."""
    data = open(path, "rb").read()
    ver, p, out = data[:16], 16, []
    while p + 40 <= len(data):
        head = data[p:p + 24]; n = struct.unpack_from("<I", head, 16)[0]
        if p + 40 + n > len(data): break
        out.append((head, data[p + 24:p + 40], data[p + 40:p + 40 + n], p + 40)); p += 40 + n
    return ver, out


def entry(key, value, day):
    head = struct.pack("<QQII", key[0], key[1], len(value), day)
    c = hash_bytes(value, hash_bytes(head))
    return head + struct.pack("<QQ", *c) + value


def all_good(path):
    ver, es = read_cache(path)
    ok = all(struct.unpack("<QQ", c) == hash_bytes(v, hash_bytes(h)) for h, c, v, _ in es)
    return ok and sum(40 + len(v) for _, _, v, _ in es) + 16 == os.path.getsize(path), len(es)


def run(exe, refdir, d, cache, wait=True):
    cmd = [sys.executable, os.path.join(HERE, "flash_engine_run.py"), exe, d, "--timeout", "120", "--", "-ddflashtest", refdir,
           "-ddtintcache", cache]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p if not wait else finish(p, d)


def finish(p, d):
    p.communicate()
    out = open(os.path.join(d, "run.out"), errors="replace").read()
    passed = "DDFLASH PASS (1 guns, 0 differing px)" in out
    damaged = sum(int(l.split(", ")[-1].split()[0]) for l in out.splitlines() if l.startswith("tint: loaded "))
    cleaned = [l for l in out.splitlines() if l.startswith("tint: cache folder")]
    return passed, damaged, cleaned[0] if cleaned else "", out


def main():
    exe, ref, root = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    want = [a for a in sys.argv[4:] if not a.startswith("gun=")]
    refdir = os.path.join(root, "ref")
    if not os.path.isdir(os.path.join(refdir, GUN)): shutil.copytree(os.path.join(ref, GUN), os.path.join(refdir, GUN))
    fresh = os.path.join(root, "fresh")	# a good cache folder, made once by the first case
    fl, tc = GUN + ".ddfl", GUN + ".ddtc"
    today = int(time.time() // 86400)

    def case(name, prepare, check):
        if want and name not in want: return
        d = os.path.join(root, name); cache = os.path.join(d, "cache")
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        shutil.copytree(fresh, cache) if name != "first" else os.makedirs(cache)
        note = prepare(cache) or ""
        passed, damaged, cleaned, out = run(exe, refdir, d, cache)
        why = check(cache, damaged, cleaned, out)
        rerun = ""
        if passed and not why and name != "first":	# the repaired folder must load clean in the next session
            p2, dmg2, _, _ = run(exe, refdir, d + "-again", cache)
            rerun = f"; next session {'PASS' if p2 else 'FAIL'}, {dmg2} damaged"
            if not p2 or dmg2: why = "next session not clean"
        print(f"{name}: {'PASS' if passed and not why else 'FAIL'} ({'pictures right' if passed else 'PICTURES WRONG'}; "
              f"{damaged} damaged noticed; {cleaned[6:] if cleaned else 'no clean line'}){rerun} {note} {why}".rstrip(), flush=True)
        if name == "first" and passed and not why:
            shutil.rmtree(fresh, ignore_errors=True); shutil.copytree(cache, fresh)

    def good_files(cache):
        for f in (fl, tc):
            ok, n = all_good(os.path.join(cache, f))
            if not ok: return f"{f} not whole after the run"
        return ""

    def nothing(cache): return None

    def damage_at(f, what):
        def prep(cache):
            p = os.path.join(cache, f); data = bytearray(open(p, "rb").read()); note = what(data, read_cache(p)[1])
            open(p, "wb").write(data); return note
        return prep

    def first_check(cache, damaged, cleaned, out):
        return "" if os.path.exists(os.path.join(cache, fl)) and os.path.exists(os.path.join(cache, tc)) else "files not written"

    def repaired(cache, damaged, cleaned, out):
        return "damage not noticed" if not damaged else good_files(cache)

    case("first", nothing, first_check)
    case("restart", nothing, lambda c, dmg, cl, o: "damage reported" if dmg else "")
    # e5a: cut in the middle of the second entry
    case("truncate", damage_at(fl, lambda d, es: d.__delitem__(slice(es[1][3] + len(es[1][2]) // 2, None))), repaired)
    # e5b: the gun layer's box height in the first entry set impossibly large (kind byte, then y0 x0 h w)
    case("header", damage_at(fl, lambda d, es: d.__setitem__(slice(es[0][3] + 9, es[0][3] + 13), struct.pack("<i", 100000))), repaired)

    # e5c: 256 bytes of the first entry's gun pixels flipped
    def flip(d, es):
        o = es[0][3] + 17 + 4000
        for i in range(o, o + 256): d[i] ^= 0xFF
    case("pixels", damage_at(fl, flip), repaired)

    # e5d: one byte changed in each analysis entry's first stored number
    def analysis(d, es):
        for _, _, v, o in es: d[o + 8] ^= 0x01
        return f"({len(es)} entries)"
    case("analysis", damage_at(tc, analysis), repaired)

    # a check value damaged, the entry itself whole
    case("check", damage_at(fl, lambda d, es: d.__setitem__(es[0][3] - 1, d[es[0][3] - 1] ^ 0x80)), repaired)

    # e5e: both files random bytes: unreadable, deleted at start, written again
    def garbage(cache):
        for f in (fl, tc): open(os.path.join(cache, f), "wb").write(os.urandom(os.path.getsize(os.path.join(cache, f))))
    # The game thread may be reading the .ddfl's header just as the worker deletes it (Windows then refuses): it is then
    # replaced by this session's save instead. Either way no unreadable file may be left.
    case("garbage", garbage, lambda c, dmg, cl, o: "" if (" old ones deleted" in cl and "0 old ones" not in cl) and not good_files(c) else "not deleted or replaced")

    # files of other gun drawing code, a stray file of another gun, and temporary files: old ones go, new ones stay
    def old_files(cache):
        for f in ("RLOldGun.ddfl", "RLOldGun.ddtc"): open(os.path.join(cache, f), "wb").write(os.urandom(16) + b"old")
        for f, age in (("RLCombatShotgun.ddfl.0000000000000001.tmp", 2 * 86400), ("RLCombatShotgun.ddfl.0000000000000002.tmp", 60)):
            p = os.path.join(cache, f); open(p, "wb").write(b"x"); t = time.time() - age; os.utime(p, (t, t))
    def old_check(cache, dmg, cl, o):
        left = sorted(os.listdir(cache))
        return "" if left == sorted([fl, tc, "RLCombatShotgun.ddfl.0000000000000002.tmp"]) and "3 old ones deleted" in cl else f"left {left}"
    case("oldfiles", old_files, old_check)

    # entries no session used for over a month are left out at the next save; recent unused ones stay
    def stale(cache):
        p = os.path.join(cache, fl); data = open(p, "rb").read()
        _, es = read_cache(p)
        cut = data[:es[1][3] + len(es[1][2]) // 2]	# the second entry cut short: the file is saved again in this run
        at = es[1][3] - 40	# the two test entries go before it, so they are read
        open(p, "wb").write(cut[:at] + entry((1, 1), b"stale" * 100, today - 40) + entry((2, 2), b"recent" * 100, today - 3) + cut[at:])
    def stale_check(cache, dmg, cl, o):
        keys = [struct.unpack_from("<QQ", h) for h, _, _, _ in read_cache(os.path.join(cache, fl))[1]]
        return "" if (2, 2) in keys and (1, 1) not in keys else f"keys {keys[:6]}"
    case("stale", stale, stale_check)

    # two games on one folder at once, three runs each, then a third game reads the result
    if not want or "shared" in want:
        d = os.path.join(root, "shared"); cache = os.path.join(d, "cache"); shutil.rmtree(d, ignore_errors=True); os.makedirs(cache)
        res = []
        for r in range(3):
            if r: shutil.rmtree(cache); os.makedirs(cache)
            ps = [(run(exe, refdir, os.path.join(d, f"r{r}g{g}"), cache, wait=False), os.path.join(d, f"r{r}g{g}")) for g in (1, 2)]
            res += [finish(p, dd)[0] for p, dd in ps]
            res.append(run(exe, refdir, os.path.join(d, f"r{r}read"), cache)[0])
            tmp = [f for f in os.listdir(cache) if f.endswith(".tmp")]
            if tmp: res.append(False)
        whole = good_files(cache)
        print(f"shared: {'PASS' if all(res) and not whole else 'FAIL'} ({sum(res)}/{len(res)} runs pass, no temporary files left) {whole}".rstrip())


if __name__ == '__main__':
    main()
