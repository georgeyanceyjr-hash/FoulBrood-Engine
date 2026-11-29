"""Replay suite: from each start position (moves of a lost game), our engine (env from VARIANT) plays on v Nokamute.
usage: playout.py ours nokamute starts.tsv secs shard nshards out.tsv   (env: PO_ENV="K=V,K=V" for ours)
starts.tsv lines: label<TAB>ourside<TAB>Base+MLP;m1;...;mk  (our side to move or not, any)."""
import sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
from uhp import Engine
ours, nk, inp, secs, shard, nsh, outp = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
t = time.strftime('%H:%M:%S', time.gmtime(int(secs))) + ('.%03d' % round((secs % 1) * 1000) if secs % 1 else '')
env = dict(os.environ)
for kv in filter(None, os.environ.get('PO_ENV', '').split(',')):
    k, v = kv.split('=', 1); env[k] = v
import subprocess
def start(path, e):
    old = dict(os.environ); os.environ.clear(); os.environ.update(e)
    try: return Engine(path)
    finally: os.environ.clear(); os.environ.update(old)
nkenv = {k: v for k, v in os.environ.items() if not k.startswith('TR_')}
A = start(ours, env); B = start(nk, nkenv)
for e in (A, B):
    e.cmd('options set Threads 1'); e.cmd('options set NumThreads 1')
lines = [l.rstrip('\n').split('\t') for l in open(inp) if l.strip()]
out = open(outp, 'a')
for i, (label, side, game) in enumerate(lines):
    if i % nsh != shard: continue
    g = game.split(';'); gt, mv = g[0], g[1:]
    for e in (A, B): e.cmd('newgame ' + gt)
    for m in mv:
        for e in (A, B): e.cmd('play ' + m)
    moves = list(mv); res = None
    while len(moves) < 400:
        s = 'W' if len(moves) % 2 == 0 else 'B'
        e = A if s == side else B
        r = e.cmd('bestmove time ' + t)[-1]
        if r.startswith(('err', 'invalid')): res = 'Draw' if 'over' in r.lower() else 'Err'; break
        st = None
        for x in (A, B):
            g2 = x.cmd('play ' + r)
            if g2 and g2[0].startswith(('err', 'invalid')): st = 'Draw' if 'over' in g2[0].lower() else 'Err'; break
            st = g2[0].split(';')[1]
        moves.append(r)
        if st in ('WhiteWins', 'BlackWins', 'Draw', 'Err'): res = st; break
    won = (res == 'WhiteWins' and side == 'W') or (res == 'BlackWins' and side == 'B')
    out.write(f"{label}\t{side}\t{res}\t{'WIN' if won else 'LOSS' if res in ('WhiteWins','BlackWins') else res}\t{len(moves)}\n"); out.flush()
    print(label, res, flush=True)
A.close(); B.close()
