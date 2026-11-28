import re, random, sys
M = 0xFFFFFFFF
def mix(h, v):
    h = (h ^ v) & M; h = (h * 16777619) & M; h ^= h >> 15; return h
def unit(seed, salt):
    x = mix(mix(seed & M, (salt * 7919) & M), 0x5bd1e995); x ^= x >> 13; x = (x * 0x2c1b3c6d) & M; x ^= x >> 16
    return (x & 0xFFFFFF) / 16777216
def roll(ls): return unit(mix(mix(0x011c9dc5, ls & M), 0x4d6f6473), 1)
L = re.findall(r'DFMODS gun \S+ seed (-?\d+) roll (\S+)', open(sys.argv[1], errors='replace').read())
print('port matches', sum(abs(roll(int(s)) - float(r)) < 1e-3 for s, r in L), len(L))
for name, seeds in (('random', [random.getrandbits(32) for _ in range(200000)]), ('seq', range(200000))):
    print(name, sum(roll(s) < 0.04 for s in seeds) / len(seeds))
hits = [s for s in (random.getrandbits(32) for _ in range(2000000)) if roll(s) < 0.04]
ex = sum(unit(mix(mix(0x011c9dc5, s), 0x4d6f6473), 2) < 0.25 for s in hits)
print('dungeon exotic share among hits', ex / len(hits), len(hits))
