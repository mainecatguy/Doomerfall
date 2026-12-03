"""Refreshes an assembled enchantedguns play folder with this checkout's Daggerfall Unity build and Doomerfall pk3s only
(test only; for changes that touch no UZDoom, bridge or launcher code). Keeps the folder's data, UZDoom and bridge.

usage: refresh_play.py <play folder>
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "play"))
import install  # noqa: E402

play = Path(sys.argv[1]).resolve()
plugins = play / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
bridge = plugins / "doomerfall_bridge.dll"
kept = bridge.read_bytes()
dfu = install.replace_tree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", play / "dfu")
plugins.mkdir(parents=True, exist_ok=True)
bridge.write_bytes(kept)
(dfu / "Portable.txt").write_text("")
install.isolate_registry(dfu)
build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
subprocess.check_call([sys.executable, str(build), str(play / "doomerfall.pk3")])
subprocess.check_call([sys.executable, str(build), "--drla", str(play / "doomerfall-drla.pk3")])
print("refreshed", play)
