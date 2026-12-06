"""Offline test of the compact death and pile records (Program.cs), on a real save's ledgers.

usage: ledger_codec.py <save.zds> [--managed DIR] [--out DIR]
  save.zds:  a Doomerfall save bundle (only read); its doomerfall/daggerfall/DoomerfallItems.json and
             DoomerfallMonsters.json are extracted and used as the old-format ledgers.
  --managed: the built game's Managed folder (default: this worktree's Daggerfall Unity build).
  --out:     where the extracted and the rewritten compact ledgers go (default: %TEMP%\\ledger_codec).
Opens no window. Exit code 0 only if every check passed.
"""
import os
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def arg(name, default):
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    save = Path(sys.argv[1])
    managed = arg("--managed", REPO / "daggerfall-unity-master" / "Builds" / "Windows64" / "DaggerfallUnity_Data" / "Managed")
    out = arg("--out", Path(os.environ.get("TEMP", ".")) / "ledger_codec")
    old = out / "old"
    old.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(save) as z:
        for name in ("DoomerfallItems.json", "DoomerfallMonsters.json"):
            (old / name).write_bytes(z.read("doomerfall/daggerfall/" + name))
    build = Path(os.environ.get("TEMP", ".")) / "ledger_codec_build"
    command = ["dotnet", "run", "--project", str(HERE / "LedgerCodecTest.csproj"), "--artifacts-path", str(build), "--",
               str(managed), str(old / "DoomerfallItems.json"), str(old / "DoomerfallMonsters.json"), str(out / "new")]
    result = subprocess.run(command)
    for name in ("DoomerfallItems.json", "DoomerfallMonsters.json"):
        new = out / "new" / name
        if new.exists():
            print(f"{name}: {(old / name).stat().st_size:,} -> {new.stat().st_size:,} bytes")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
