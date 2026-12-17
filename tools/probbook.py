"""Probability book: let FoulBrood vary its opening the way strong players do.

The book (one move per position until now) is kept; where strong players chose another move in a book position
often enough, that move is added with a weight from how often they played it, once a search finds it about as
good as the book move. The engine already picks book moves at random by weight.

  stats   probbook.py stats ENGINE BOOK OUT.json GAMES.jsonl...
          Replays the games (first PLY plies), counts the moves strong players made in each position (matched over
          the 12 board symmetries) and lists the book positions with a popular alternative, with each candidate
          and the book move written for one real occurrence of the position.
  verify  probbook.py verify ENGINE CANDS.json SECS
          Searches the position after the book move and after each candidate (book off); keeps a candidate when
          its score is within MARGIN of the book move's (viewer scale, FoulBrood's view). Writes the results back.
  build   probbook.py build BOOK CANDS.json NEWBOOK
          Rewrites the book: each position with an accepted candidate gets its book move plus the candidates,
          weighted by the strong players' counts (the book move keeps at least half).
"""
import json
import math
import os
import subprocess
import sys
from collections import defaultdict

PLY = 14            # the first 7 moves of each side
STRONG = 1900       # a move counts when its player is rated this high, or is one of the top bots
TOP_BOTS = {'Antsy', 'Formi'}
MIN_POS = 8         # strong-player visits to a position before it can vary
MIN_MOVE = 4        # times a candidate must have been played
MIN_SHARE = 0.15    # share of those visits
MARGIN = 10         # viewer-scale points a candidate may fall short of the book move

view = lambda s: (100 if s > 0 else -100) if abs(s) > 99000 else round(100 * math.tanh(s / 666))


def uhp(engine, lines, env=None, timeout=3600):
    p = subprocess.run([engine], input='\n'.join(lines) + '\nexit\n', capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, **(env or {})))
    blocks = p.stdout.split('\nok\n')
    return blocks[1:], p.stderr  # the first block is the id


def games_from(paths):
    for path in paths:
        for line in open(path, encoding='utf-8'):
            x = json.loads(line)
            if x.get('gt') != 'MLP':
                continue
            hist = [(a + ' ' + b).strip() for a, b in x['hist']]
            yield x['id'], hist, (x['w'], x.get('wr') or 0), (x['b'], x.get('br') or 0)


def strong(player):
    name, rating = player
    return name in TOP_BOTS or rating >= STRONG


def canon_keys(engine, games, chunk=400):
    """For each game, the canonical key (min over the 12 symmetries) of every position up to PLY."""
    out = {}
    for c in range(0, len(games), chunk):
        part = games[c:c + chunk]
        cmds = []
        for gid, hist, _, _ in part:
            cmds.append('newgame Base+MLP')
            for i in range(min(PLY, len(hist)) + 1):
                cmds += ['symkey %d' % t for t in range(12)]
                if i < min(PLY, len(hist)):
                    cmds.append('play ' + hist[i])
        blocks, _ = uhp(engine, cmds, {'TR_BOOK': 'none'})
        it = iter(blocks)
        for gid, hist, _, _ in part:
            next(it)
            keys = []
            for i in range(min(PLY, len(hist)) + 1):
                ks = [next(it).strip().split('\n')[-1] for _ in range(12)]
                keys.append((min(ks), ks))
                if i < min(PLY, len(hist)):
                    r = next(it)
                    if 'err' in r or 'invalid' in r.lower():
                        break
            out[gid] = keys
        print('  keys for %d/%d games' % (min(c + chunk, len(games)), len(games)), file=sys.stderr, flush=True)
    return out


def stats(engine, book_path, out_path, paths):
    book_keys = {l.split()[0] for l in open(book_path) if l.strip() and not l.startswith('#')}
    games = list(games_from(paths))
    seen = set(); games = [g for g in games if not (g[0] in seen or seen.add(g[0]))]
    cache = out_path + '.keys.json'
    if os.path.exists(cache):
        keys = json.load(open(cache))
    else:
        keys = canon_keys(engine, games)
        json.dump(keys, open(cache, 'w'))
    visits = defaultdict(lambda: defaultdict(int))  # parent canon -> child canon -> strong count
    sample = {}  # parent canon -> (moves before, raw symkeys)
    for gid, hist, w, b in games:
        ks = keys.get(gid) or []
        for i in range(len(ks) - 1):
            parent, child = ks[i][0], ks[i + 1][0]
            if parent not in sample:
                sample[parent] = (hist[:i], ks[i][1])
            if strong(w if i % 2 == 0 else b):
                visits[parent][child] += 1
    cands = []
    for parent, kids in visits.items():
        total = sum(kids.values())
        if total < MIN_POS:
            continue
        moves_before, syms = sample[parent]
        in_book = [k for k in syms if k in book_keys]
        if not in_book:
            continue
        popular = {c: n for c, n in kids.items() if n >= MIN_MOVE and n / total >= MIN_SHARE}
        if len(popular) < 1:
            continue
        cands.append(dict(parent=parent, moves=moves_before, book_key=in_book[0], syms=syms, total=total, kids=popular))
    print('%d games, %d positions seen, %d book positions with popular moves' % (len(games), len(visits), len(cands)),
          file=sys.stderr)
    # Each candidate as a move in this occurrence's orientation (valid moves, matched by the child's canonical key),
    # and the book move for the same occurrence.
    cmds = []
    for c in cands:
        cmds += ['newgame Base+MLP'] + ['play ' + m for m in c['moves']] + ['validmoves']
    blocks, _ = uhp(engine, cmds, {'TR_BOOK': 'none'})
    it = iter(blocks)
    for c in cands:
        next(it)
        for _ in c['moves']:
            next(it)
        c['valid'] = [m for m in next(it).strip().split('\n')[-1].split(';') if m]
    cmds = []
    for c in cands:
        for m in c['valid']:
            cmds += ['newgame Base+MLP'] + ['play ' + x for x in c['moves'] + [m]] + ['symkey %d' % t for t in range(12)]
    blocks, _ = uhp(engine, cmds, {'TR_BOOK': 'none'})
    it = iter(blocks)
    for c in cands:
        child_move, child_of = {}, {}
        for m in c['valid']:
            next(it)
            for _ in c['moves'] + [m]:
                next(it)
            k = min(next(it).strip().split('\n')[-1] for _ in range(12))
            child_move.setdefault(k, m)
            child_of[m] = k
        c['kid_moves'] = {child_move.get(k, '?'): n for k, n in c['kids'].items()}
        c['child_of'] = child_of
        del c['valid']
    # The book move here: the engine's answer with the book on (instant when the position is in the book).
    cmds = []
    for c in cands:
        cmds += ['newgame Base+MLP'] + ['play ' + m for m in c['moves']] + ['bestmove depth 1']
    blocks, _ = uhp(engine, cmds, {'TR_BOOK': book_path})
    it = iter(blocks)
    for c in cands:
        next(it)
        for _ in c['moves']:
            next(it)
        c['book_move'] = next(it).strip().split('\n')[-1]
        main_child = c['child_of'].get(c['book_move'])
        c['main_count'] = next((n for m, n in c['kid_moves'].items() if c['child_of'].get(m) == main_child), 0)
        c['alts'] = {m: n for m, n in c['kid_moves'].items() if m != '?' and c['child_of'].get(m) != main_child}
        del c['child_of'], c['kids']
    cands = [c for c in cands if c['alts']]
    json.dump(cands, open(out_path, 'w'), indent=1)
    print('%d positions with an alternative, %d alternatives to check' % (len(cands), sum(len(c['alts']) for c in cands)),
          file=sys.stderr)


def search(engine, moves, secs):
    cmds = ['newgame Base+MLP'] + ['play ' + m for m in moves] + ['bestmove time 00:00:%02d' % secs]
    p = subprocess.run([engine], input='\n'.join(cmds) + '\nexit\n', capture_output=True, text=True, timeout=secs * 3 + 60,
                       env=dict(os.environ, TR_BOOK='none'))
    score = None
    for l in p.stderr.split('\n'):
        if l.startswith('FoulBroodScore v2;') and 'kind=final' in l:
            score = int(dict(x.split('=', 1) for x in l.split(';')[1:] if '=' in x)['score'])
    return score


def verify(engine, path, secs):
    cands = json.load(open(path))
    for n, c in enumerate(cands, 1):
        if 'main_view' not in c:
            s = search(engine, c['moves'] + [c['book_move']], secs)
            c['main_view'] = None if s is None else -view(s)
        c.setdefault('checked', {})
        for m in c['alts']:
            if m in c['checked']:
                continue
            s = search(engine, c['moves'] + [m], secs)
            v = None if s is None else -view(s)
            ok = v is not None and c['main_view'] is not None and v >= c['main_view'] - MARGIN
            c['checked'][m] = dict(view=v, ok=ok)
            print('%3d/%d ply %2d book %-12s %4s | %-12s %4s %s' % (n, len(cands), len(c['moves']), c['book_move'],
                  c['main_view'], m, v, 'KEEP' if ok else '-'), flush=True)
        json.dump(cands, open(path, 'w'), indent=1)


def build(book_path, path, out_path):
    cands = json.load(open(path))
    lines = open(book_path).read().split('\n')
    drop, add, n_pos, n_alt = set(), [], 0, 0
    for c in cands:
        keep = {m: c['alts'][m] for m, r in c.get('checked', {}).items() if r['ok']}
        if not keep:
            continue
        # The book move keeps at least half; the strong players' choices share the rest by how often they were played.
        main = max(c['main_count'], sum(keep.values()), 1)
        total = main + sum(keep.values())
        drop.update(c['syms'])
        # Written under this occurrence's own key, with every move as played from it.
        add.append('%s %d %s' % (c['syms'][0], round(1000 * main / total), c['book_move']))
        for m, n in keep.items():
            add.append('%s %d %s' % (c['syms'][0], max(1, round(1000 * n / total)), m))
        n_pos += 1
        n_alt += len(keep)
    out = [l for l in lines if not (l and not l.startswith('#') and l.split()[0] in drop)]
    while out and not out[-1]:
        out.pop()
    open(out_path, 'w').write('\n'.join(out + add) + '\n')
    print('%d positions now vary (%d extra moves); %d old lines replaced' % (n_pos, n_alt, len(lines) - len(out)),
          file=sys.stderr)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stats':
        stats(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    elif mode == 'verify':
        verify(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        build(sys.argv[2], sys.argv[3], sys.argv[4])
