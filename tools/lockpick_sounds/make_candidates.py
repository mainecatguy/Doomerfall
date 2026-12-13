"""Lockpick minigame sound candidates (goal: lockpicking minigame sounds, 2026-12-12).

Cuts each candidate sound out of the local game data into a WAV (or copies an OGG/WAV as is) and writes a listening
page, index.html, with one player per candidate, plus play.bat to open it. Nothing is written into the repo: the output
folder is outside it (default D:\\dev\\DoomDaggerfall-loop\\review\\lockpick-sounds).

    python tools/lockpick_sounds/make_candidates.py [--out <folder>]

Sources:
  - Daggerfall: DAGGER.SND clips (8-bit mono 11025 Hz), clip number = record index, as UZDoom's dd_weather.cpp reads it.
  - Doom: DOOM.WAD / DOOM2.WAD lumps in the Doom sound format (format 3, 8-bit unsigned, 16 pad bytes each end).
  - DRLA set (Arsenal, Monsters, DRLAX): the extracted files in GameMods/ExtractedData (Doom format, WAV or OGG).
"""
import argparse, html, io, struct, sys, wave
from pathlib import Path

GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods\ExtractedData")
ARSENAL = MODS / "DoomRL_Arsenal_1.1.5" / "sounds"
DRLAX = MODS / "DRLAX_1.2b" / "sounds"

# (id, source kind, source, label, description guessed from the name and use; nobody has listened yet)
DF, WAD, FILE = "df", "wad", "file"
CANDIDATES = {
    "1. Pick hits a white target": [
        ("1a", DF, 360, "Daggerfall clip 360, ButtonClick", "Daggerfall's menu button click. Short dry click."),
        ("1b", DF, 328, "Daggerfall clip 328, ActivateRatchet", "Ratchet turn used by Daggerfall mechanisms."),
        ("1c", DF, 383, "Daggerfall clip 383, EquipJewellery", "Small metal jingle when putting on a ring or amulet."),
        ("1d", DF, 377, "Daggerfall clip 377, EquipShortBlade", "Short blade drawn or equipped. Light metal scrape."),
        ("1e", WAD, ("DOOM.WAD", "DSSWTCHN"), "DOOM.WAD, DSSWTCHN", "Doom's wall switch click."),
        ("1f", WAD, ("DOOM.WAD", "DSITEMUP"), "DOOM.WAD, DSITEMUP", "Doom's small item pickup blip."),
        ("1g", FILE, ARSENAL / "weapons" / "legendary" / "neuralstunner" / "DSNSCLIK", "DRLA Arsenal, weapons/neuralstunnerclick (DSNSCLIK)", "A weapon click."),
        ("1h", FILE, ARSENAL / "weapons" / "reloading" / "DSGLKCK", "DRLA Arsenal, weapons/pistolcock (DSGLKCK)", "Pistol slide racked. Crisp metal click."),
        ("1i", FILE, ARSENAL / "pda" / "Menu_Focus.wav", "DRLA Arsenal, UI/PDA/Select (Menu_Focus.wav)", "DRLA's PDA menu select tick. Electronic."),
    ],
    "2. Lock opens (every target hit)": [
        ("2a", DF, 316, "Daggerfall clip 316, ActivateLockUnlock", "The sound Daggerfall itself plays when a lock is picked (DaggerfallActionDoor.PickedLockSound)."),
        ("2b", DF, 19, "Daggerfall clip 19, ActivateGears", "Gears turning, from Daggerfall's dungeon mechanisms."),
        ("2c", DF, 74, "Daggerfall clip 74, AmbientGoldPieces", "Coins jingling. A reward cue."),
        ("2d", DF, 107, "Daggerfall clip 107, Bells", "Bell ring. Long tail."),
        ("2e", WAD, ("DOOM.WAD", "DSSWTCHX"), "DOOM.WAD, DSSWTCHX", "Doom's exit switch. A heavier clunk than the wall switch."),
        ("2f", WAD, ("DOOM.WAD", "DSGETPOW"), "DOOM.WAD, DSGETPOW", "Doom's powerup pickup. Rising tone."),
        ("2g", FILE, ARSENAL / "misc" / "DSKEYPK", "DRLA Arsenal, misc/keypickup (DSKEYPK)", "DRLA's keycard pickup."),
        ("2h", FILE, ARSENAL / "misc" / "DSASSEMB", "DRLA Arsenal, weapons/assembly (DSASSEMB)", "DRLA's assembly / mod pack installed. Mechanical."),
        ("2i", FILE, ARSENAL / "misc" / "DSASSEM2", "DRLA Arsenal, hud/assemblyconfirm (DSASSEM2)", "DRLA's assembly confirmed beep."),
        ("2j", FILE, ARSENAL / "pda" / "Menu_OK.wav", "DRLA Arsenal, UI/PDA/Activate (Menu_OK.wav)", "DRLA's PDA OK confirm."),
        ("2k", FILE, DRLAX / "misc" / "FACHIEVE.ogg", "DRLAX, FACHIEVE.ogg", "DRLAX's achievement sound."),
    ],
    "3. Miss, pick survives (a retry is used)": [
        ("3a", DF, 428, "Daggerfall clip 428, Parry1", "Weapon parry: blade glancing off blade."),
        ("3b", DF, 431, "Daggerfall clip 431, Parry4", "Weapon parry, another of the nine."),
        ("3c", DF, 434, "Daggerfall clip 434, Parry7", "Weapon parry, another of the nine."),
        ("3d", DF, 300, "Daggerfall clip 300, DiceRoll", "Dice rolling."),
        ("3e", WAD, ("DOOM.WAD", "DSNOWAY"), "DOOM.WAD, DSNOWAY", "Doom's 'can't use that' grunt. A voice."),
        ("3f", WAD, ("DOOM.WAD", "DSSTNMOV"), "DOOM.WAD, DSSTNMOV", "Doom's stone or floor scrape (moving floor loop)."),
        ("3g", FILE, ARSENAL / "misc" / "DSHUDERR", "DRLA Arsenal, hud/error (DSHUDERR)", "DRLA's HUD error buzz."),
        ("3h", FILE, ARSENAL / "misc" / "DSASSEM3", "DRLA Arsenal, hud/assemblycancel (DSASSEM3)", "DRLA's assembly cancelled."),
        ("3i", FILE, ARSENAL / "pda" / "Menu_Cancel.wav", "DRLA Arsenal, UI/PDA/Cancel (Menu_Cancel.wav)", "DRLA's PDA cancel."),
        ("3j", FILE, ARSENAL / "weapons" / "exotic" / "DSCTRFAI", "DRLA Arsenal, weapons/combattranslocatorfail (DSCTRFAI)", "DRLA's translocator fail."),
    ],
    "4. Pick breaks, targets reset": [
        ("4a", DF, 7, "Daggerfall clip 7, PlayerDoorBash", "The player bashing a door. Heavy thud."),
        ("4b", DF, 108, "Daggerfall clip 108, Hit1", "A weapon hit."),
        ("4c", DF, 435, "Daggerfall clip 435, Parry8", "Weapon parry, another of the nine."),
        ("4d", DF, 436, "Daggerfall clip 436, Parry9", "Weapon parry, the last of the nine."),
        ("4e", WAD, ("DOOM.WAD", "DSSGCOCK"), "DOOM.WAD, DSSGCOCK", "Doom's shotgun pump. Metal clack."),
        ("4f", WAD, ("DOOM.WAD", "DSPSTOP"), "DOOM.WAD, DSPSTOP", "Doom's lift stop. Metal clunk."),
        ("4g", WAD, ("DOOM.WAD", "DSPUNCH"), "DOOM.WAD, DSPUNCH", "Doom's fist hit."),
        ("4h", FILE, ARSENAL / "generic" / "DSARMXP1", "DRLA Arsenal, armor/break (DSARMXP1)", "DRLA's armor breaking. Snap or shatter."),
        ("4i", FILE, ARSENAL / "generic" / "DSARMXP2", "DRLA Arsenal, armor/break (DSARMXP2)", "The other armor break."),
    ],
}


def find(path, _name):
    p = Path(path)
    return p if p.exists() else None


def wav_bytes(pcm8, rate):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(rate); w.writeframes(pcm8)
    return buf.getvalue()


def dagger_clips():
    data = (GAME / "DAGGER" / "ARENA2" / "DAGGER.SND").read_bytes()
    count, kind = struct.unpack_from("<hH", data, 0)
    assert kind == 0x0200 and count > 0, "DAGGER.SND is not a number-record BSA"
    sizes = [struct.unpack_from("<II", data, len(data) - 8 * count + 8 * i)[1] for i in range(count)]
    clips, at = [], 4
    for s in sizes:
        clips.append(data[at:at + s]); at += s
    return clips


def wad_lump(wad, name):
    data = (GAME / "wads" / wad).read_bytes()
    _, n, diro = struct.unpack_from("<4sii", data, 0)
    for i in range(n):
        pos, size, nm = struct.unpack_from("<ii8s", data, diro + 16 * i)
        if nm.rstrip(b"\0").decode("ascii", "replace").upper() == name:
            return data[pos:pos + size]
    return None


def doom_sound(raw):
    """Doom format 3 -> (pcm8, rate), or None if it is not that format."""
    if len(raw) < 8:
        return None
    fmt, rate, n = struct.unpack_from("<HHI", raw, 0)
    if fmt != 3 or n < 32 or 8 + n > len(raw):
        return None
    return raw[8 + 16:8 + n - 16], rate


def produce(cid, kind, src, out, clips):
    """Writes the candidate; returns (file name, seconds) or (None, why)."""
    if kind == DF:
        pcm = clips[src] if src < len(clips) else b""
        if not pcm:
            return None, "empty clip"
        name = f"{cid}-daggerfall-clip{src:03d}.wav"
        (out / name).write_bytes(wav_bytes(pcm, 11025))
        return name, len(pcm) / 11025
    if kind == WAD:
        raw = wad_lump(*src)
        if raw is None:
            return None, "lump not found"
        d = doom_sound(raw)
        if not d:
            return None, "not Doom sound format"
        name = f"{cid}-doom-{src[1]}.wav"
        (out / name).write_bytes(wav_bytes(*d))
        return name, len(d[0]) / d[1]
    path = find(src, src.name)
    if not path:
        return None, "file not found"
    raw = path.read_bytes()
    stem = path.stem
    if raw[:4] == b"RIFF":
        name = f"{cid}-drla-{stem}.wav"
        (out / name).write_bytes(raw)
        try:
            with wave.open(str(out / name)) as w:
                return name, w.getnframes() / w.getframerate()
        except Exception:
            return name, None
    if raw[:4] == b"OggS":
        name = f"{cid}-drla-{stem}.ogg"
        (out / name).write_bytes(raw)
        return name, None
    d = doom_sound(raw)
    if d:
        name = f"{cid}-drla-{stem}.wav"
        (out / name).write_bytes(wav_bytes(*d))
        return name, len(d[0]) / d[1]
    return None, "unknown format " + repr(raw[:4])


PAGE_HEAD = """<!doctype html><html><head><meta charset="utf-8"><title>Lockpick sound candidates</title>
<style>body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;background:#16161a;color:#ddd}
h2{margin-top:2rem;border-bottom:1px solid #444}table{border-collapse:collapse;width:100%}td{padding:.35rem .5rem;vertical-align:middle;border-bottom:1px solid #2a2a30}
td.id{font-weight:bold;width:3rem}audio{height:2rem}small{color:#999}</style></head><body>
<h1>Lockpick minigame: sound candidates</h1>
<p>Press play on each. Pick one per moment (or none, or ask for more). Reply with the ids, for example <b>1a, 2a, 3g, 4h</b>.
Descriptions are guesses from the names; nobody has listened yet.</p>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=r"D:\dev\DoomDaggerfall-loop\review\lockpick-sounds")
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    clips = dagger_clips()
    page = [PAGE_HEAD]
    report = []
    for moment, items in CANDIDATES.items():
        page.append(f"<h2>{html.escape(moment)}</h2><table>")
        for cid, kind, src, label, desc in items:
            name, secs = produce(cid, kind, src, out, clips)
            if not name:
                report.append(f"{cid} SKIPPED ({secs}): {label}")
                continue
            length = f"{secs:.2f} s" if secs else ""
            report.append(f"{cid} {name} {length} {label}")
            page.append(f'<tr><td class="id">{cid}</td><td><audio controls preload="none" src="{html.escape(name)}"></audio></td>'
                        f"<td>{html.escape(label)} <small>{length}</small><br><small>{html.escape(desc)}</small></td></tr>")
        page.append("</table>")
    page.append("</body></html>")
    (out / "index.html").write_text("\n".join(page), encoding="utf-8")
    (out / "play.bat").write_text('@echo off\r\nstart "" "%~dp0index.html"\r\n', encoding="ascii")
    print("\n".join(report))
    print(f"wrote {out / 'index.html'}")


if __name__ == "__main__":
    sys.exit(main())
