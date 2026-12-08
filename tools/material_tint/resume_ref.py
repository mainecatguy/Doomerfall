"""Finishes a port_ref.py reference folder: runs port_ref.py --only for every gun not yet listed as done in the part logs.
usage: python resume_ref.py OUTDIR LOGDIR [PROCESSES]
Logs: LOGDIR/ref-*.log (lines 'Gun: N frames, ...' mark finished guns); new logs are LOGDIR/ref-r<i>.log.
A gun folder from a stopped run is rewritten. Keep OUTDIR and LOGDIR outside the repo (derived from game data)."""
import glob, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'final'))
import port_ref

out, logs = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
done = set()
for f in glob.glob(os.path.join(logs, 'ref-*.log')):
    for line in open(f, errors='replace'):
        m = re.match(r'(\w+): (\d+ frames|no frames)', line)
        if m: done.add(m.group(1))
rest = [g for g in port_ref.guns() if g not in done]
print(len(port_ref.guns()), 'guns,', len(done), 'done,', len(rest), 'left', flush=True)
procs = []
for i in range(n):
    part = rest[i::n]
    if part:
        log = open(os.path.join(logs, f'ref-r{i}.log'), 'a')
        procs.append(subprocess.Popen([sys.executable, os.path.join(HERE, 'port_ref.py'), out, '--only', ','.join(part)], stdout=log, stderr=subprocess.STDOUT))
for p in procs: p.wait()
print('all done')
