"""Collapse test: positions from real hivegame.com games where FoulBrood thought it stood level or better, played a move, and
the opponent's reply dropped its score by 50 or more (viewer scale). Made from the 15-16 Dec games (tools/hg-collapses-1216.json).

  verify:  collapse_check.py verify engine positions.json secs [threads]
           Deep search of each position: the move it would play with time, and the scores (FoulBrood's view, viewer scale) of
           that move and of the move played in the game. Writes the results back into positions.json ("deep").
  test:    collapse_check.py test engine positions.json secs [threads] [ENV=V ...]
           Plays each verified position (deep best clearly better than the game move) at a bot-like time.
           Solved = it avoids the game move; exact = it plays the deep move.
"""
import json, math, os, subprocess, sys

view = lambda s: (100 if s > 0 else -100) if abs(s) > 99000 else round(100 * math.tanh(s / 666))
tstr = lambda s: '%02d:%02d:%02d' % (int(s) // 3600, (int(s) // 60) % 60, int(s) % 60)


def run(eng, moves, secs, threads, env=None):
    cmd = ('options set Threads %d\n' % threads if threads else '') + 'newgame Base+MLP\n' + ''.join('play %s\n' % m for m in moves)
    cmd += 'bestmove time %s\nexit\n' % tstr(secs)
    p = subprocess.run([eng], input=cmd, capture_output=True, text=True, timeout=secs * 3 + 60,
                       env=dict(os.environ, TR_BOOK='none', **(env or {})))
    lines = [l.strip() for l in p.stdout.split('\n') if l.strip()]
    errs = [l for l in lines if l.startswith(('err', 'invalidmove'))]
    if errs:
        raise RuntimeError(errs[0])
    move = [l for l in lines if l != 'ok' and not l.startswith(('id ', 'Mosquito', 'info'))][-1]
    score = None  # side to move's view, from the engine's final report on stderr
    for l in p.stderr.split('\n'):
        if l.startswith('FoulBroodScore v2;') and 'kind=final' in l:
            f = dict(x.split('=', 1) for x in l.split(';')[1:] if '=' in x)
            score = int(f['score'])
    return move, score


def key(eng, moves):
    """The position's hash: two notations of one move (a different neighbour named) give the same key."""
    cmd = 'newgame Base+MLP\n' + ''.join('play %s\n' % m for m in moves) + 'key\nexit\n'
    out = [l.strip() for l in subprocess.run([eng], input=cmd, capture_output=True, text=True, timeout=60).stdout.split('\n')]
    return [l for l in out if l and l != 'ok'][-1]


def same(eng, moves, a, b):
    return a == b or key(eng, moves + [a]) == key(eng, moves + [b])


def verify(eng, path, secs, threads):
    pos = json.load(open(path))
    for p in pos:
        best, s_best = run(eng, p['moves'], secs, threads)
        # the game move: search the reply position and negate
        _, s_reply = run(eng, p['moves'] + [p['played']], secs, threads)
        p['deep'] = dict(secs=secs, best=best, best_view=None if s_best is None else view(s_best),
                         played_view=None if s_reply is None else -view(s_reply))
        d = p['deep']
        d['real'] = not same(eng, p['moves'], d['best'], p['played']) and d['best_view'] is not None and d['played_view'] is not None \
            and d['best_view'] - d['played_view'] >= 20
        print('%-34s game %-12s deep %-12s %5s vs %5s  %s' % (p['name'], p['played'], best, d['best_view'], d['played_view'],
                                                              'MISTAKE' if d['real'] else 'no clear mistake'), flush=True)
    json.dump(pos, open(path, 'w'), indent=1)


def test(eng, path, secs, threads, env):
    pos = [p for p in json.load(open(path)) if p.get('deep', {}).get('real')]
    solved = exact = 0
    for p in pos:
        got, _ = run(eng, p['moves'], secs, threads, env)
        s, e = not same(eng, p['moves'], got, p['played']), same(eng, p['moves'], got, p['deep']['best'])
        solved += s; exact += e
        print('%-34s %-12s %s' % (p['name'], got, 'exact' if e else 'solved' if s else 'FAILED (game move)'), flush=True)
    print('solved %d/%d, exact %d/%d at %ss' % (solved, len(pos), exact, len(pos), secs))


if __name__ == '__main__':
    mode, eng, path, secs = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
    threads = int(sys.argv[5]) if len(sys.argv) > 5 and '=' not in sys.argv[5] else 0  # 0: the engine's default, as in games
    env = dict(a.split('=', 1) for a in sys.argv[5:] if '=' in a)
    verify(eng, path, secs, threads) if mode == 'verify' else test(eng, path, secs, threads, env)
