"""Opens FlowCards on this checkout in its own window. Run with pythonw.exe (the FlowCards shortcut does), so no
console window opens. Closing the window stops FlowCards.

FlowCards lives in D:\\dev\\FlowCards. Set FLOWCARDS to use another copy. Make the shortcut with make_shortcut.py.
"""
import os
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


def message(text):
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, text, "FlowCards", 0x10)


def main():
    flowcards = Path(os.environ.get("FLOWCARDS") or r"D:\dev\FlowCards")
    if not (flowcards / "appwindow.py").is_file():
        message(f"No FlowCards with its own window in {flowcards}.\n\n"
                "Set FLOWCARDS to the FlowCards folder, or update that copy.")
        return 2
    sys.path.insert(0, str(flowcards))
    import flowcards as fc
    return fc.main(["window", "--project", str(PROJECT)])


if __name__ == "__main__":
    sys.exit(main())
