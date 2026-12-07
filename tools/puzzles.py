"""Puzzle test: the positions where FoulBrood missed a clearly better move v Nokamute. Solved = it does not play the
blunder (and 'exact' = it plays the deep search's move). usage: puzzles.py engine blunders.json secs workers [ENV=V ...]"""
import json, os, subprocess, sys
from multiprocessing import Pool
ENG, SRC, SECS, W = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); ENV = dict(a.split('=', 1) for a in sys.argv[5:])
def puzzles():
    out = []
    for g in json.load(open(SRC)):
        r = [x for x in g['rows'] if 'fall' in x]
        if not r: continue
        c = max(r, key=lambda x: x['fall'])
        if c['view'] - c['played_view'] >= 25 and c['view'] > -40:
            out.append((g['moves'][:c['ply']], c['played'], c['deep_best']))
    return out
def solve(p):
    moves, bad, best = p
    env = dict(os.environ, TR_BOOK='none', **ENV)
    cmd = 'options set Threads 1\nnewgame Base+MLP\n' + ''.join('play %s\n' % m for m in moves) + 'bestmove time 00:00:%02d\nexit\n' % int(float(SECS))
    out = subprocess.run([ENG], input=cmd, capture_output=True, text=True, env=env, timeout=120).stdout.split('\n')
    mv = [l for l in out if l and l != 'ok' and not l.startswith(('id', 'Mosquito', 'err'))]
    got = mv[-1] if mv else ''
    return got != bad, got == best
if __name__ == '__main__':
    P = puzzles()
    with Pool(W) as pool: res = pool.map(solve, P)
    print(f"{' '.join(sys.argv[5:]) or 'base'}: avoided the blunder {sum(a for a,_ in res)}/{len(P)}, played the deep move {sum(b for _,b in res)}/{len(P)}", flush=True)
