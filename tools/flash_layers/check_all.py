"""Self-checks on every firing frame of every DRLA gun. Writes OUTDIR/checks.tsv and prints flagged frames and a summary.
usage: python check_all.py OUTDIR [--only NAME,...]      (all guns: about an hour)"""
import os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprites as S, decompose as D

FLAGS = dict(rebuild_mean=2.0,   # the layers must give the firing frame back
             ghost_share=.05,    # flash pixels identical to the gun under them
             dark_share=.05,     # dark gun-outline pixels labelled flash
             redrawn=.25)        # a quarter of the frame redrawn: the pre-shot probably does not fit
KEYS = ['gun', 'fire', 'pre', 'kind', 'match', 'rebuild_mean', 'rebuild_max', 'flash_px', 'light_px', 'halo_px',
        'ghost_share', 'dark_share', 'redrawn', 'flags', 'error']


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    rows, done, t0 = [], set(), time.time()
    for n in S.guns():
        if only and n not in only: continue
        seq = S.frame_sequence(S.actors[n][1])
        pairs, _ = S.firing_pairs(seq)
        sig = tuple(sorted(k for k, _ in pairs))
        if not pairs or sig in done: continue          # guns that share all their firing frames are checked once
        done.add(sig)
        try:
            frames, gc = D.decompose_gun(n)
            for k, pre, F, d in frames:
                c = D.checks(d, F, gc)
                c['flags'] = ','.join(f for f, lim in FLAGS.items() if c[f] > lim)
                rows.append(dict(gun=n, fire=k, pre=pre, **c))
                if c['flags']: print(n, k, c['flags'], {f: c[f] for f in FLAGS}, flush=True)
        except Exception as e:
            rows.append(dict(gun=n, error=repr(e))); print(n, 'ERROR', repr(e), flush=True)
    with open(os.path.join(out, 'checks.tsv'), 'w') as f:
        f.write('\t'.join(KEYS) + '\n')
        for r in rows: f.write('\t'.join(str(r.get(k, '')) for k in KEYS) + '\n')
    c = collections.Counter(x for r in rows for x in r.get('flags', '').split(',') if x)
    print(f"{len(rows)} frames, {len(done)} guns, {sum(1 for r in rows if r.get('flags'))} flagged {dict(c)}, "
          f"{sum(1 for r in rows if r.get('error'))} errors, {time.time() - t0:.0f}s")


if __name__ == '__main__':
    main()
