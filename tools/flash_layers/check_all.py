"""Self-checks on every firing frame of every DRLA gun. Writes OUTDIR/checks.tsv and prints flagged frames and a summary.
usage: python check_all.py OUTDIR [--only NAME,...]      (all guns: a few minutes)"""
import os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S, decompose as D

FLAGS = dict(rebuild_mean=2.0,   # the layers must give the firing frame back
             ghost_share=.05,    # flash pixels identical to the gun under them
             dark_share=.05,     # dark gun-outline pixels labelled flash
             redrawn=.25)        # a quarter of the frame redrawn: the pre-shot probably does not fit
KEYS = ['gun', 'fire', 'pre', 'kind', 'match', 'rebuild_mean', 'rebuild_max', 'flash_px', 'light_px', 'halo_px',
        'ghost_share', 'dark_share', 'redrawn', 'flags', 'error']


def flags(c):
    """Names of the checks that failed, from decompose.checks()."""
    return [f for f, lim in FLAGS.items() if c[f] > lim]


def check(n):
    """One gun -> its rows for checks.tsv."""
    try:
        frames, gc = D.decompose_gun(n); rows = []
        for k, pre, F, d in frames:
            c = D.checks(d, F, gc); rows.append(dict(gun=n, fire=k, pre=pre, **c, flags=','.join(flags(c))))
        return rows
    except Exception as e: return [dict(gun=n, error=repr(e))]


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    rows, done, todo, t0 = [], set(), [], time.time()
    for n in S.guns():
        if only and n not in only: continue
        seq = S.frame_sequence(S.actors[n][1])
        pairs, _ = S.firing_pairs(seq)
        sig = tuple(sorted(k for k, _ in pairs))
        if not pairs or sig in done: continue          # guns that share all their firing frames are checked once
        done.add(sig); todo.append(n)
    for r in (r for gun in S.parallel(check, todo) for r in gun):
        rows.append(r)
        if r.get('error'): print(r['gun'], 'ERROR', r['error'], flush=True)
        elif r['flags']: print(r['gun'], r['fire'], r['flags'], {f: r[f] for f in FLAGS}, flush=True)
    with open(os.path.join(out, 'checks.tsv'), 'w') as f:
        f.write('\t'.join(KEYS) + '\n')
        for r in rows: f.write('\t'.join(str(r.get(k, '')) for k in KEYS) + '\n')
    c = collections.Counter(x for r in rows for x in r.get('flags', '').split(',') if x)
    print(f"{len(rows)} frames, {len(done)} guns, {sum(1 for r in rows if r.get('flags'))} flagged {dict(c)}, "
          f"{sum(1 for r in rows if r.get('error'))} errors, {time.time() - t0:.0f}s")


if __name__ == '__main__':
    main()
