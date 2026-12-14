"""Waits until a file contains a text (or the timeout passes), then prints the lines matching a pattern.

Usage: python tools/collision_check/wait_for.py <file> <text> <timeout seconds> [<print regex>]
"""
import os
import re
import sys
import time

path, text, timeout = sys.argv[1], sys.argv[2], float(sys.argv[3])
pattern = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
end = time.time() + timeout
while time.time() < end:
    if os.path.exists(path) and text in open(path, errors="replace").read():
        break
    time.sleep(10)
else:
    print("timed out")
if pattern and os.path.exists(path):
    for line in open(path, errors="replace"):
        if pattern.search(line):
            print(line.rstrip())
