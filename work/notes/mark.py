import os, sys
p = r"D:\dev\DoomDaggerfall-build\installkeep\play\dfu\PortableAppdata"
if sys.argv[1] == "make":
    os.makedirs(p + r"\Saves\marker", exist_ok=True)
    open(p + r"\keys.marker", "w").write("keys")
    open(p + r"\Saves\marker\save.marker", "w").write("save")
for root, d, f in os.walk(p):
    for n in f:
        print(os.path.join(root, n))
