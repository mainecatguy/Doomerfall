"""Card "Each ammo sounds different": the loaded ammo changes the gun's own shot sound (Actor.DD_ShotSound,
dd_shotsound.cpp, DoomerfallAmmoSounds.zs).

DOOM.WAD E1M1 with play_drlax.bat's DRLA set and the Doomerfall mod, sound on at sound-effect volume 0 (the engine mixes
as usual and nothing is heard; OpenAL Soft's null output gave no voices), with
+set dd_ammosound_test <tier>. The player fires a few DRLA shell and bullet guns three times each, then reloads.
The engine logs every sound it gives an ammo's change to ("ammo sound: ..."). For each tier:
  - Regular (0): no sound is changed.
  - Every other tier: every shot changes at least one sound, with the tier's volume, pitch, bass and treble; no
    channel's volume is above 1; nothing changes during the reloads.

usage: python quiet_run.py --sound --timeout 600 -- python tools/ammosounds/sound_test.py <uzdoom.exe> <work folder> [tiers]
"""
import os, re, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
MOD = REPO / "mods" / "doomerfall" / "src"
BAD = re.compile(r'Script error, "(e1sound|uzdoom|src)|(e1sound|uzdoom)\.pk3:zscript\S*, line \d+|DoomerfallAmmoSound\S*\.zs, line|\bFatal error|VM execution aborted', re.I)

# tier: (volume, pitch, bass, treble) as DoomerfallAmmoSounds plays them (boosts held to 2 dB); Ebony by type.
EXPECT = {1: (1, .97, 0, 0), 2: (1, 1.04, 0, 0), 3: (.6, 1.15, -6, 0), 4: (1, .87, 2, 0), 5: (1, 1.05, 0, 2),
          6: (1, .76, 0, 0), 7: (.5, 1.05, -6, 0), 9: (1, .81, 2, 0)}
EBONY = {"shell": (1, .88, 2, 0), "bullet": (1, .69, 2, 0)}
GUNS = [("RLShotgun", "shell"), ("RLCombatShotgun", "shell"), ("RLPistol", "bullet"), ("RLMinigun", "bullet"),
        ("RLMysteriousMagnum", "bullet"), ("RLGaussRifle", "bullet")]

HARNESS = """version "4.10"
class E1Sound : EventHandler
{
	int step, shots, fireTic;
	bool reloaded;
	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 15) return;
		if (level.maptime == 15) S_ResumeSound(false); // a window that never has focus starts with sound paused
		static const String Guns[] = { %GUNS% };
		p.attackdown = false;
		if (step >= Guns.Size()) return;
		if (shots == 0 && fireTic == 0)
		{
			class<Weapon> k = Guns[step];
			if (!k) { Console.Printf("E1SOUND missing %s", Guns[step]); step++; if (step == Guns.Size()) Console.Printf("E1SOUND done"); return; }
			mo.GiveInventory(k, 1);
			p.PendingWeapon = Weapon(mo.FindInventory(k));
			fireTic = -1;
		}
		let w = p.ReadyWeapon;
		if (w && w.AmmoType1) mo.GiveInventory(w.AmmoType1, 400);
		if (w && w.AmmoType2) mo.GiveInventory(w.AmmoType2, 400);
		if (shots >= 3)
		{
			if (!reloaded && level.maptime - fireTic > 35)
			{
				reloaded = true;
				Console.Printf("E1SOUND reload %s", w ? w.GetClassName() : 'none');
				let r = w ? w.FindState("Reload") : null;
				if (r) p.SetPsprite(PSP_WEAPON, r);
			}
			if (level.maptime - fireTic > 110)
			{
				Console.Printf("E1SOUND next");
				step++; shots = 0; fireTic = 0; reloaded = false;
				if (step == Guns.Size()) Console.Printf("E1SOUND done");
			}
			return;
		}
		if ((p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && w && level.maptime - fireTic > 30)
		{
			shots++; fireTic = level.maptime;
			Console.Printf("E1SOUND fire %s", w.GetClassName());
			mo.FireWeapon(null);
			mo.A_StartSound("weapons/shotgun", CHAN_VOICE);
			Console.Printf("E1SOUND playing %d %d direct %d", mo.IsActorPlayingSound(CHAN_WEAPON), mo.IsActorPlayingSound(7), mo.IsActorPlayingSound(CHAN_VOICE));
		}
	}
}
"""


def run(exe, files, work, name, extra):
    out = work / f"{name}.out"
    env = dict(os.environ)
    # Sound keeps playing in a window that never gets focus (a private desktop): set before the first pause.
    (work / f"{name}.ini").write_text("[GlobalSettings]\ni_soundinbackground=true\ni_pauseinbackground=false\n")
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"),
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", "+snd_backend", "openal", "+snd_sfxvolume", "0", "+snd_musicvolume", "0", "-nomusic", "+i_soundinbackground", "1", *extra, "+map", "E1M1"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT, env=env)
        deadline = time.monotonic() + 120
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.3)
                text = out.read_text(errors="replace")
                if "E1SOUND done" in text or BAD.search(text):
                    time.sleep(0.5)
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    tiers = [int(t) for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else list(range(10))
    work.mkdir(parents=True, exist_ok=True)
    h = work / "e1sound.pk3"
    with zipfile.ZipFile(h, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("%GUNS%", ", ".join(f'"{g}"' for g, _ in GUNS)))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E1Sound" }\n')
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}", flush=True)

    kinds = dict(GUNS)
    for tier in tiers:
        lines = run(exe, [MODS / n for n in DRLA] + [MOD, h], work, f"tier{tier}", ["+set", "dd_ammosound_test", str(tier)])
        bad = [l for l in lines if BAD.search(l)]
        check(not bad and any("E1SOUND done" in l for l in lines), f"tier {tier}: E1M1 ran {bad[:2]}")
        check(any("EFX enabled" in l for l in lines), f"tier {tier}: sound on (OpenAL)")
        gun, phase, per = None, None, {}
        for l in lines:
            if m := re.match(r"E1SOUND fire (\S+)", l): gun, phase = m[1], "fire"; per.setdefault(gun, {"fire": [], "reload": [], "shots": 0})["shots"] += 1
            elif l.startswith("E1SOUND reload"): phase = "reload"
            elif l.startswith("E1SOUND next"): phase = None
            elif l.startswith("E1SOUND missing"): print("  ", l)
            elif m := re.match(r"ammo sound: (after|at start) (\S+) channel (-?\d+) volume ([\d.]+) pitch ([\d.]+) bass (-?[\d.]+) treble (-?[\d.]+)", l):
                if gun and phase: per[gun][phase].append((m[2], float(m[4]), float(m[5]), float(m[6]), float(m[7]), m[1]))
                elif gun: per[gun].setdefault("between", []).append(m[2])
        for g, d in per.items():
            changed = d["fire"]
            names = sorted({c[0] for c in changed})
            print(f"  tier {tier} {g}: {d['shots']} shots, {len(changed)} changed sounds {names}; during reload {[c[0] for c in d['reload']]}")
            if tier == 0:
                check(not changed and not d["reload"], f"tier 0 {g}: Regular changes no sound")
                continue
            vol, pitch, bass, treble = EBONY[kinds.get(g, "bullet")] if tier == 8 else EXPECT[tier]
            check(len(changed) >= d["shots"], f"tier {tier} {g}: every shot changed ({len(changed)} sounds for {d['shots']} shots)")
            check(all(c[1] <= 1.0001 for c in changed), f"tier {tier} {g}: no volume above 1")
            check(all(abs(c[3] - bass) < .01 and abs(c[4] - treble) < .01 for c in changed), f"tier {tier} {g}: bass {bass} treble {treble}")
            check(not d["reload"], f"tier {tier} {g}: reload sounds unchanged")
            check(all(abs(c[2] - pitch) < .005 for c in changed), f"tier {tier} {g}: pitch x{pitch} (the guns play at pitch 1)")
            pitches = sorted({round(c[2], 3) for c in changed})
            print(f"    pitches {pitches[:6]} volumes {sorted({round(c[1], 3) for c in changed})[:6]} (expect x{pitch} pitch, x{vol} volume)")
    print("RESULT", "PASS" if fails == 0 else f"FAIL ({fails})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
