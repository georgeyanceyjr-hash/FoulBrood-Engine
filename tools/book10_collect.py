"""Collect early positions (plies 0..MAXPLY-1) from expert games (both 1900+), HotFrass games, and bot-archive games.
Output positions.json: canonical key -> {n, us, ply, pre, moves:{move:[count,wins_for_mover]}}."""
import json, subprocess, sys, multiprocessing as mp
ENG = '/home/claude/foulbrood-engine/target/release/thoraxrex'
MAXPLY = int(sys.argv[1]) if len(sys.argv) > 1 else 10

def games():
    out = []
    for l in open('expert.jsonl'):
        x = json.loads(l)
        if x.get('gt') not in ('MLP', 'Base+MLP'): continue
        if min(x.get('wr') or 0, x.get('br') or 0) < 1900: continue
        win = (x.get('status') or {}).get('Finished', {}) or {}
        w = win.get('Winner') if isinstance(win, dict) else None
        out.append(dict(src='expert', moves=[(p + ' ' + d).strip() for p, d in x['hist']], win=w))
    for l in open('arch2.jsonl'):
        x = json.loads(l)
        if x.get('gt') not in ('MLP', 'Base+MLP'): continue
        if 'HotFrass' not in (x.get('w'), x.get('b')): continue
        out.append(dict(src='us', moves=x['hist'], win=x.get('win')))
    for l in open('games.jsonl'):
        x = json.loads(l)
        r = x.get('result') or ''
        out.append(dict(src='us', moves=x['moves'], win='White' if r.startswith('White') else 'Black' if r.startswith('Black') else None))
    return out

class E:
    def __init__(s):
        s.p = subprocess.Popen([ENG], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1); s.r()
    def r(s):
        L = []
        while True:
            l = s.p.stdout.readline().rstrip('\n')
            if l == 'ok': return L
            L.append(l)
    def c(s, x): s.p.stdin.write(x + '\n'); s.p.stdin.flush(); return s.r()

def work(chunk):
    e = E(); res = []
    for g in chunk:
        e.c('newgame Base+MLP'); pre = []
        for ply, mv in enumerate(g['moves'][:MAXPLY]):
            ks = [e.c('symkey %d' % t)[-1] for t in range(12)]
            res.append((min(ks), g['src'], ply, ';'.join(pre), mv, g['win']))
            out = e.c('play ' + mv)
            if out and out[-1].startswith('err'): break
            pre.append(mv)
    e.c('exit') if False else None
    return res

if __name__ == '__main__':
    G = games(); print(len(G), 'games', sum(g['src'] == 'us' for g in G), 'ours', flush=True)
    chunks = [G[i::8] for i in range(8)]
    with mp.Pool(4) as p: rows = [r for part in p.map(work, chunks) for r in part]
    pos = {}
    for k, src, ply, pre, mv, win in rows:
        d = pos.setdefault(k, dict(n=0, us=0, ply=ply, pre=pre, moves={}))
        d['n'] += 1; d['us'] += src == 'us'
        if ply < d['ply']: d['ply'], d['pre'] = ply, pre
        side = 'White' if ply % 2 == 0 else 'Black'
        m = d['moves'].setdefault(mv, [0, 0]); m[0] += 1; m[1] += (win == side)
    json.dump(pos, open('positions.json', 'w'))
    print(len(pos), 'positions')
