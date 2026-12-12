"""Fails (exit 1) if Doomerfall code can put anything into Doom's network stream.

Owner, 2026-12-10: nothing from Daggerfall may go through Doom's network events; it all goes through the
shared-memory bridge. Doom's network stream is a fixed buffer emptied only when a tic runs, so events sent while a
Daggerfall window pauses Doom overflowed it ("Attempted to write past end of stream").

Checked:
1. Doomerfall engine C++ (UZDoom/src dd_*.cpp/.h, hw_dd*/hw_df*, bridge/) never calls SendNetworkEvent,
   SendNetworkCommand, SendNetworkBuffer, Net_Write* or names DEM_NETEVENT. Engine -> mod events use
   DD_LocalEventPost (UZDoom/src/dd_localevents.cpp). Vendored lines tagged [Doomerfall] are checked the same way.
2. Doomerfall ZScript (mods/doomerfall, tools/dungeon_converter templates) never calls SendNetworkCommand or
   SendNetworkBuffer. EventHandler.SendNetworkEvent is the mod's standard call; in a bridge session the engine
   takes it off the network (check 3), and without Daggerfall it is stock Doom behaviour.
3. EventManager::SendNetworkEvent (UZDoom/src/events.cpp) hands events to DD_LocalEventCapture before it writes
   anything to the network.

Usage: python check_no_netevents.py [repo root]. Run by the UZDoom build (target doomerfall_netevent_check).
"""
import pathlib
import re
import sys

FORBIDDEN_CPP = re.compile(r"\b(SendNetworkEvent|SendNetworkCommand|SendNetworkBuffer|Net_Write\w*|DEM_NETEVENT)\b")
FORBIDDEN_ZS = re.compile(r"\b(SendNetworkCommand|SendNetworkBuffer)\b")
# The capture file itself names SendNetworkEvent only in comments; comments are stripped before matching.
LINE_COMMENT = re.compile(r"//.*$")
# Exact lines allowed, with why. Keep this short; each entry carries no Daggerfall data.
ALLOWED = {
    # Test only (-dfsavetest auto<N>): asks Doom's own autosave, a one-byte stock command, as the autosave key would.
    ("dd_bridge_test.cpp", "Net_WriteInt8(DEM_CHECKAUTOSAVE);"),
}


def code_lines(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    for number, line in enumerate(text.splitlines(), 1):
        yield number, line


def strip_strings(line):
    return re.sub(r'"(\\.|[^"\\])*"', '""', line)


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[2]).resolve()
    src = root / "UZDoom" / "src"
    failures = []

    engine_files = [p for p in src.rglob("*") if p.suffix in (".cpp", ".h") and re.match(r"(dd_|hw_dd|hw_df)", p.name)]
    engine_files += [p for p in (root / "bridge").rglob("*") if p.suffix in (".cpp", ".h", ".c")]
    for path in engine_files:
        for number, line in code_lines(path):
            code = strip_strings(LINE_COMMENT.sub("", line))
            if (path.name, code.strip()) in ALLOWED:
                continue
            if FORBIDDEN_CPP.search(code):
                failures.append(f"{path.relative_to(root)}:{number}: Doomerfall engine code writes to the network: {line.strip()}")

    for path in src.rglob("*"):
        if path.suffix not in (".cpp", ".h") or path in engine_files:
            continue
        for number, line in code_lines(path):
            if "[Doomerfall]" in line and FORBIDDEN_CPP.search(strip_strings(LINE_COMMENT.sub("", line))):
                failures.append(f"{path.relative_to(root)}:{number}: [Doomerfall] line writes to the network: {line.strip()}")

    zs_dirs = [root / "mods" / "doomerfall", root / "tools" / "dungeon_converter"]
    for folder in zs_dirs:
        for path in folder.rglob("*"):
            if path.suffix.lower() not in (".zs", ".zsc", ".txt") or not path.is_file():
                continue
            for number, line in code_lines(path):
                if FORBIDDEN_ZS.search(LINE_COMMENT.sub("", line)):
                    failures.append(f"{path.relative_to(root)}:{number}: Doomerfall ZScript sends a network command: {line.strip()}")

    events = (src / "events.cpp").read_text(encoding="utf-8", errors="replace")
    body = re.search(r"bool EventManager::SendNetworkEvent\(.*?\n\{(.*?)\n\}", events, flags=re.S)
    if not body:
        failures.append("UZDoom/src/events.cpp: EventManager::SendNetworkEvent not found")
    else:
        text = body.group(1)
        call = re.search(r"if\s*\(\s*DD_LocalEventCapture\(\s*name\s*,[^)]*\)\s*\)\s*return\s+true\s*;", text)
        write = text.find("Net_Write")
        if not call or write < 0 or call.start() > write:
            failures.append("UZDoom/src/events.cpp: SendNetworkEvent must hand events to DD_LocalEventCapture before Net_Write")

    if failures:
        print("check_no_netevents: FAIL", file=sys.stderr)
        for failure in failures:
            print("  " + failure, file=sys.stderr)
        return 1
    print(f"check_no_netevents: PASS ({len(engine_files)} engine files, mod and converter ZScript, events.cpp capture)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
