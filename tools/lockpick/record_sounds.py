"""Records what the lockpicking minigame really outputs as sound, and finds its sounds in the recording.

Runs tools/lockpick/harness on E1M1 with sound on, like run_minigame.py --sounds, but with OpenAL Soft's wave writer as
the only output device (alsoft.ini beside a copy of the engine: drivers = wave), so the game's mixed audio goes to a
wav file and nothing reaches the PC's speakers. Then it looks for each minigame sound in the recording by normalised
cross-correlation with the source clip (Daggerfall's DAGGER.SND clips 360 and 316, and the owner's break wav), and
compares the counts with the moments the log says were started.

    python -I tools/lockpick/record_sounds.py --engine <folder with uzdoom.exe, soft_oal.dll, sndfile.dll> --out <dir>

Exit 0 when every logged moment's sound is found in the recording.
"""
import argparse, os, re, shutil, struct, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
BREAK = os.path.join(ROOT, "mods", "doomerfall", "src", "sounds", "lockpick", "DFLPBRK.wav")
THRESHOLD = 0.6  # normalised correlation counted as the clip being there


def dagger_clip(n):
    """A DAGGER.SND record as float samples at 11025 Hz (as dd_weather.cpp ClipSound reads it)."""
    d = open(os.path.join(ARENA2, "DAGGER.SND"), "rb").read()
    count, typ = struct.unpack_from("<hH", d, 0)
    assert typ == 0x0200, "DAGGER.SND is not a number-record BSA"
    dirofs = len(d) - 8 * count
    at = 4
    for i in range(count):
        size = struct.unpack_from("<I", d, dirofs + i * 8 + 4)[0]
        if i == n:
            return (np.frombuffer(d[at:at + size], np.uint8).astype(np.float64) - 128) / 128, 11025
        at += size
    raise ValueError(n)


def read_wav(path):
    """Mono float samples and the rate, for PCM 8/16/32-bit and float32 (plain or extensible)."""
    d = open(path, "rb").read()
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(d):
        cid, size = d[pos:pos + 4], struct.unpack_from("<I", d, pos + 4)[0]
        body = d[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            fmt = struct.unpack_from("<HHIIHH", body, 0)
            if fmt[0] == 0xFFFE:
                fmt = (struct.unpack_from("<H", body, 24)[0],) + fmt[1:]
        elif cid == b"data":
            data = body
        pos += 8 + size + (size & 1)
    tag, ch, rate, _, _, bits = fmt
    if tag == 3:
        s = np.frombuffer(data[:len(data) // 4 * 4], np.float32).astype(np.float64)
    elif bits == 8:
        s = (np.frombuffer(data, np.uint8).astype(np.float64) - 128) / 128
    elif bits == 16:
        s = np.frombuffer(data[:len(data) // 2 * 2], np.int16).astype(np.float64) / 32768
    else:
        s = np.frombuffer(data[:len(data) // 4 * 4], np.int32).astype(np.float64) / 2 ** 31
    s = s[:len(s) // ch * ch].reshape(-1, ch).mean(axis=1)
    return s, rate


def resample(s, rate, to):
    n = int(len(s) * to / rate)
    return np.interp(np.arange(n) * rate / to, np.arange(len(s)), s)


def find(rec, ref, rate):
    """Times (seconds) where ref appears in rec: normalised cross-correlation peaks above THRESHOLD. Each match found
    is subtracted (scaled) before the next search, so copies that overlap (two misses a few tics apart) are each found."""
    rec = rec.copy()
    ref = ref - ref.mean()
    n = len(ref)
    rr = np.sum(ref * ref)
    size = 1 << int(np.ceil(np.log2(len(rec) + n)))
    fref = np.conj(np.fft.rfft(ref, size))
    hits = []
    for _ in range(64):
        corr = np.fft.irfft(np.fft.rfft(rec, size) * fref, size)[:len(rec) - n + 1]
        c = np.concatenate([[0], np.cumsum(rec)])
        c2 = np.concatenate([[0], np.cumsum(rec * rec)])
        win = c[n:] - c[:-n]
        energy = (c2[n:] - c2[:-n]) - win * win / n
        norm = corr / np.sqrt(np.maximum(energy, 1e-12) * rr)
        norm[energy < 1e-7] = 0
        k = int(np.argmax(norm))
        if norm[k] <= THRESHOLD:
            break
        hits.append((k / rate, float(norm[k]), float(np.abs(rec[k:k + n]).max())))
        rec[k:k + n] -= ref * (corr[k] / rr)
    return sorted(hits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=45)
    ap.add_argument("--music", default="0", help="snd_musicvolume (0.5 is the default a demo plays with)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    eng = os.path.join(a.out, "engine")
    os.makedirs(eng, exist_ok=True)
    for f in ["brightmaps.pk3", "game_support.pk3", "game_widescreen_gfx.pk3", "lights.pk3", "sndfile.dll",
              "soft_oal.dll", "uzdoom.exe", "uzdoom.pk3", "fm_banks", "soundfonts"]:
        src = os.path.join(a.engine, f)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(eng, f), dirs_exist_ok=True)
        else:
            shutil.copy2(src, eng)
    wav = os.path.join(a.out, "output.wav")
    if os.path.exists(wav):
        os.remove(wav)
    with open(os.path.join(eng, "alsoft.ini"), "w") as f:
        f.write("[general]\ndrivers = wave\n\n[wave]\nfile = %s\n" % wav.replace("\\", "/"))
    log = os.path.join(a.out, "record.log")
    cmd = [sys.executable, QUIET, "--timeout", str(a.timeout), "--sound", "--", os.path.join(eng, "uzdoom.exe"),
           "-iwad", IWAD, "-file", os.path.join(ROOT, "mods", "doomerfall", "src"),
           os.path.join(ROOT, "tools", "lockpick", "harness"), "-ddarena2", ARENA2,
           "-config", os.path.join(a.out, "record.ini"), "-skill", "3", "+map", "E1M1", "+vid_fullscreen", "0",
           "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
           "+snd_mastervolume", "1", "+snd_sfxvolume", "1", "+snd_musicvolume", a.music, "-stdout"]
    with open(log, "w", encoding="utf-8") as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    text = open(log, encoding="utf-8", errors="replace").read()
    done = re.search(r"LPTEST done \d+/\d+", text)
    print(done.group(0) if done else "LPTEST did not finish")
    moments = re.findall(r"DFLOCKPICK sound (\w+) \S+ (started|not playing)", text)
    started = {}
    for m, s in moments:
        if s == "started":
            started[m] = started.get(m, 0) + 1
    print("LOGGED started", started, "not playing", [m for m, s in moments if s != "started"])
    if not os.path.exists(wav) or os.path.getsize(wav) < 1000:
        print("NO RECORDING at", wav)
        return 1
    rec, rate = read_wav(wav)
    print("RECORDING %.1f s at %d Hz, peak %.3f" % (len(rec) / rate, rate, np.abs(rec).max()))
    refs = {"clip_360": dagger_clip(360), "clip_316": dagger_clip(316), "break": read_wav(BREAK)}
    found = {}
    for name, (s, r) in refs.items():
        hits = find(rec, resample(s, r, rate), rate)
        found[name] = len(hits)
        print("FOUND %s %d: %s" % (name, len(hits), ", ".join("%.2fs (corr %.2f, peak %.2f)" % h for h in hits)))
    if a.music != "0":
        # What the sounds compete with: the recording's level with no minigame sound, in 50 ms windows.
        b = rate // 20
        w = np.sqrt((rec[:len(rec) // b * b].reshape(-1, b) ** 2).mean(axis=1))
        print("BED (music and the rest) rms median %.3f, 90th percentile %.3f, peak %.3f" % (
            np.median(w), np.percentile(w, 90), np.abs(rec).max()))
    want = {"clip_360": started.get("hit", 0), "clip_316": started.get("open", 0),
            "break": started.get("break", 0) + started.get("retry", 0)}
    ok = all(found[k] >= v for k, v in want.items()) and all(v > 0 for v in want.values())
    print("WANT", want, "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
