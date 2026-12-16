#!/usr/bin/env python3
"""Makes the FlowCards shortcut for this checkout: it runs open_flowcards.pyw with pythonw.exe, so double-clicking it
opens the board in its own window with no console window.

  python scripts/flowcards/make_shortcut.py                 (puts FlowCards.lnk on the desktop)
  python scripts/flowcards/make_shortcut.py --to <folder>   (puts it there instead)
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]

PS = r"""
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:FC_LNK)
$s.TargetPath = $env:FC_TARGET
$s.Arguments = '"' + $env:FC_SCRIPT + '"'
$s.WorkingDirectory = $env:FC_PROJECT
$s.Description = 'FlowCards for ' + $env:FC_PROJECT
if ($env:FC_ICON) { $s.IconLocation = $env:FC_ICON }
$s.Save()
"""


def edge_icon():
    for root in (os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES")):
        p = Path(root or "", r"Microsoft\Edge\Application\msedge.exe")
        if root and p.is_file():
            return f"{p},0"
    return ""


def desktop():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                         capture_output=True, text=True)
    return Path(out.stdout.strip() or Path.home() / "Desktop")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--to", help="folder for FlowCards.lnk (default: the desktop)")
    a = ap.parse_args()
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.is_file():
        print(f"No pythonw.exe next to {sys.executable}", file=sys.stderr)
        return 1
    lnk = Path(a.to or desktop()) / "FlowCards.lnk"
    env = dict(os.environ, FC_LNK=str(lnk), FC_TARGET=str(pythonw), FC_SCRIPT=str(HERE / "open_flowcards.pyw"),
               FC_PROJECT=str(PROJECT), FC_ICON=edge_icon())
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS], env=env,
                       capture_output=True, text=True)
    if r.returncode != 0 or not lnk.is_file():
        print(f"Could not make {lnk}: {r.stderr.strip()}", file=sys.stderr)
        return 1
    print(f"Made {lnk}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
