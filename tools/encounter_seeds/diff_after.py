"""Shows the audit lines that changed after a save and load: diff_after.py <audit output file>."""
import sys

lines = open(sys.argv[1]).read().splitlines()
before = {l.split(":")[0]: l for l in lines if l.startswith("DSPOT cell")}
after = {l[6:].split(":")[0]: l[6:] for l in lines if l.startswith("AFTER DSPOT cell")}
for i, (key, line) in enumerate(after.items()):
    if i < 10:
        print("BEFORE", before.get(key))
        print("AFTER ", line)
print(len(after), "changed of", len(before))
