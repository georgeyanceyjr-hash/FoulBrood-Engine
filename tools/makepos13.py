"""Positions for book v13 (8 Dec: rebuild the book with the new, faster engine and the latest games).
usage: makepos13.py ENGINE OUT
Rows: priority|seconds|times seen|ply|moves before|why, in priority order (makebook11.py searches each orientation once, first row wins).
 1 loss   every position HotFrass was to move in, plies 0-23, in its lost/drawn online games (old list + games since 21 Nov), 45 s
 1 nk     the Nokamute holes found on 1 Dec (book12 rows), 45 s
 2 skeleton  every opening through both sides' second moves, 25 s
 3 seenN  positions real games reach (expert 1900+ both, HotFrass games, the Antsy dance), plies 0-23: seen 3-4 -> 15 s, 5-9 -> 30 s, 10+ -> 45 s
 4 early  the first 4 moves of each side (plies 0-7) of every HotFrass game, and expert positions there seen twice, 15 s
(the 8 Dec engine is about twice as fast as the one that built v11, so these are still deeper searches)"""
import json, sys, subprocess, collections, multiprocessing as mp

ENG, OUT = sys.argv[1], sys.argv[2]
W = '/home/claude/book10/'; B = '/home/claude/bookwork/'
NEW = '/home/claude/bookwork/hivegame-recent-1208.jsonl'


class E:
    def __init__(s):
        s.p = subprocess.Popen([ENG], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env={'TR_BOOK': 'none', 'PATH': '/usr/bin'}); s.r()
    def r(s):
        L = []
        while True:
            l = s.p.stdout.readline().rstrip('\n')
            if l == 'ok': return L
            L.append(l)
    def c(s, x): s.p.stdin.write(x + '\n'); s.p.stdin.flush(); return s.r()


def winner(st):
    if isinstance(st, dict):
        f = st.get('Finished')
        if isinstance(f, dict): return f.get('Winner')
    return None


def games():
    seen = set(); out = []
    def add(gid, src, moves, win, hot_side=None):
        if gid in seen: return
        seen.add(gid); out.append(dict(src=src, moves=moves, win=win, hot=hot_side))
    for f in (NEW, W + 'expert.jsonl'):
        for l in open(f):
            x = json.loads(l)
            if x.get('gt') not in ('MLP', 'Base+MLP'): continue
            mv = [(p + ' ' + d).strip() for p, d in x['hist']]
            hot = 'White' if x.get('w') == 'HotFrass' else 'Black' if x.get('b') == 'HotFrass' else None
            if hot: add(x['id'], 'us', mv, winner(x.get('status')), hot)
            elif min(x.get('wr') or 0, x.get('br') or 0) >= 1900: add(x['id'], 'expert', mv, winner(x.get('status')))
    for l in open(W + 'arch2.jsonl'):
        x = json.loads(l)
        if x.get('gt') not in ('MLP', 'Base+MLP') or 'HotFrass' not in (x.get('w'), x.get('b')): continue
        add(x['id'], 'us', x['hist'], x.get('win'), 'White' if x.get('w') == 'HotFrass' else 'Black')
    for l in open(W + 'games.jsonl'):
        x = json.loads(l); r = x.get('result') or ''
        add(x['id'], 'us', x['moves'], 'White' if r.startswith('White') else 'Black' if r.startswith('Black') else None,
            'White' if x.get('white') == 'HotFrass' else 'Black')
    return out


def work(chunk):
    e = E(); res = []
    for g in chunk:
        e.c('newgame Base+MLP'); pre = []
        for ply, mv in enumerate(g['moves'][:24]):
            k = min(e.c('symkey %d' % t)[-1] for t in range(12))
            res.append((k, g['src'], ply, ';'.join(pre), g['win'], g['hot']))
            o = e.c('play ' + mv)
            if o and o[-1].startswith('err'): break
            pre.append(mv)
    return res


def canon_rows(lines):
    e = E(); res = []
    for pre in lines:
        e.c('newgame Base+MLP')
        for m in [m for m in pre.split(';') if m]: e.c('play ' + m)
        res.append(min(e.c('symkey %d' % t)[-1] for t in range(12)))
    return res


if __name__ == '__main__':
    G = games()
    print(len(G), 'games:', collections.Counter(g['src'] for g in G), file=sys.stderr)
    with mp.Pool(8) as p: rows = [r for part in p.map(work, [G[i::16] for i in range(16)]) for r in part]
    pos = {}
    for k, src, ply, pre, win, hot in rows:
        d = pos.setdefault(k, dict(n=0, us=0, ply=ply, pre=pre, loss=False))
        d['n'] += 1; d['us'] += src == 'us'
        if ply < d['ply']: d['ply'], d['pre'] = ply, pre
        side = 'White' if ply % 2 == 0 else 'Black'
        if hot and hot == side and win != hot: d['loss'] = True
    dance = json.load(open(W + 'dance_positions.json'))
    for k, v in dance.items():
        if v['ply'] > 23: continue
        d = pos.setdefault(k, dict(n=0, us=0, ply=v['ply'], pre=v['pre'], loss=False))
        d['n'] += v['n']
        if v['ply'] < d['ply']: d['ply'], d['pre'] = v['ply'], v['pre']
    out = []
    # 1: losses (old list rows keep their lines; new ones from the games) and the Nokamute holes
    for l in open(B + 'book11-positions.txt'):
        if l.startswith('#'): continue
        f = l.rstrip('\n').split('|')
        if f[5] == 'loss': out.append((1, 45, f[2], f[3], f[4], 'loss'))
    for k, d in pos.items():
        if d['loss']: out.append((1, 45, d['n'], d['ply'], d['pre'], 'loss'))
    for l in open(B + 'book12-positions.txt'):
        f = l.rstrip('\n').split('|')
        if len(f) == 5: out.append((1, 45, 1, int(f[2]), f[3], 'nk'))
    for l in open(B + 'book11-positions.txt'):
        if l.startswith('#'): continue
        f = l.rstrip('\n').split('|')
        if f[5] == 'skeleton': out.append((2, 25, f[2], f[3], f[4], 'skeleton'))
    seen = sorted(((d['n'], d['ply'], d['pre']) for d in pos.values() if d['n'] >= 3), key=lambda t: (-t[0], t[1]))
    for n, ply, pre in seen: out.append((3, 15 if n < 5 else 30 if n < 10 else 45, n, ply, pre, 'seen%d' % n))
    early = sorted(((d['n'], d['ply'], d['pre']) for d in pos.values() if d['ply'] <= 7 and d['n'] < 3 and (d['us'] or d['n'] >= 2)), key=lambda t: (t[1], -t[0]))
    for n, ply, pre in early: out.append((4, 15, n, ply, pre, 'early'))
    # drop exact duplicates (same orientation class) keeping the first; the builder dedupes again by canonical key
    keys = canon_rows([r[4] for r in out])
    first = set(); final = []
    for r, k in zip(out, keys):
        if k in first: continue
        first.add(k); final.append(r)
    with open(OUT, 'w') as f:
        f.write('# Book v13 (8 Dec): the new engine, the latest games. priority|seconds|times seen|ply|moves before|why\n')
        f.write('# 1 = HotFrass lost/drawn games online (45 s) and the 1 Dec Nokamute holes, 2 = every opening through both sides second moves (25 s),\n')
        f.write('# 3 = positions real games reach seen 3+ times (15-45 s), 4 = the first 4 moves of each side in every HotFrass game, expert ones seen twice (15 s).\n')
        for r in final: f.write('|'.join(str(x) for x in r) + '\n')
    c = collections.Counter(r[5] if not r[5].startswith('seen') else 'seen' for r in final)
    secs = sum(r[1] for r in final)
    print(len(final), 'positions', dict(c), 'search time %.1f h on 6 workers' % (secs / 6 / 3600), file=sys.stderr)
