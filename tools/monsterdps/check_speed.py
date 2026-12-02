"""Checks that faster-than-real-time runs give the same results as real time.

usage: python tools/monsterdps/check_speed.py <uzdoom.exe> <workdir> [--set BlackImp1,Demon] [--maxsecs 15]
                                            [--fast 50]

Runs run_dps.py twice with the same -rngseed, at i_timescale 1 and at --fast, and compares the per-run rows. The
playsim is tic-based and the test player's input is set in its own PlayerThink, so the rows should match exactly.
"""
import argparse
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('work')
    ap.add_argument('--set', default='BlackImp1,Demon')
    ap.add_argument('--maxsecs', default='15')
    ap.add_argument('--fast', default='50')
    a = ap.parse_args()
    rows = {}
    for ts in ('1', a.fast):
        work = os.path.join(a.work, 'ts' + ts)
        subprocess.run([sys.executable, os.path.join(HERE, 'run_dps.py'), a.exe, work, '--set', a.set, '--runs', '1',
                        '--maxsecs', a.maxsecs, '--timescale', ts, '--timeout', '120'])
        with open(os.path.join(work, 'strafe', 'dps.csv'), encoding='utf-8') as f:
            rows[ts] = [(r['cls'], r['dmg'], r['hits'], r['tics']) for r in csv.DictReader(f)]
        print(f'timescale {ts}: {rows[ts]}')
    same = rows['1'] == rows[a.fast] and rows['1']
    print('PASS identical results' if same else 'FAIL results differ')
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())
