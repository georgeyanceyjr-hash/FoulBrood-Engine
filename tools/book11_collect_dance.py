"""Positions in the first MAXPLY plies of the 'Antsy dance' games (Black: G, then B, then Q in a straight line)."""
import json, sys, multiprocessing as mp, collections
from book10_collect import E
MAXPLY = int(sys.argv[1]) if len(sys.argv) > 1 else 20
def work(chunk):
    e = E(); res = []
    for g in chunk:
        e.c('newgame Base+MLP')
        pre = []
        for ply, mv in enumerate(g[:MAXPLY]):
            ks = [e.c('symkey %d' % t)[-1] for t in range(12)]
            res.append((min(ks), ply, ';'.join(pre)))
            out = e.c('play ' + mv)
            if out and out[-1].startswith('err'): break
            pre.append(mv)
    return res
if __name__ == '__main__':
    G = [g['moves'] for g in json.load(open(sys.argv[2] if len(sys.argv) > 2 else '../dance.json'))]
    with mp.Pool(4) as p: rows = [r for part in p.map(work, [G[i::8] for i in range(8)]) for r in part]
    pos = {}
    for k, ply, pre in rows:
        d = pos.setdefault(k, dict(n=0, ply=ply, pre=pre)); d['n'] += 1
        if ply < d['ply']: d['ply'], d['pre'] = ply, pre
    json.dump(pos, open('dance_positions.json', 'w')); print(len(pos), 'positions')
