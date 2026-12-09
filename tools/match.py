"""Play a UHP engine match. usage: match.py engA engB games secs [gametype] [seed]"""
import random, sys, time, os
# Tests are held while queue/NO-TESTS exists (29 Nov: no games until the trainer is confirmed fixed).
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'queue', 'NO-TESTS')):
    print('tests on hold (queue/NO-TESTS)', flush=True); sys.exit(0)
sys.path.insert(0, os.path.dirname(__file__))
from uhp import Engine

DEPTH = int(os.environ.get('MATCH_DEPTH', '0'))
DEPTH_B = int(os.environ.get('MATCH_DEPTH_B', '0'))  # engine B (the opponent) searches to a fixed depth, e.g. Nokamute d7
OPPB = [None]  # engine B (the opponent) may get its own time: MATCH_SECS_B
_sb = float(os.environ.get('MATCH_SECS_B', '0') or 0)
TB = (time.strftime('%H:%M:%S', time.gmtime(int(_sb))) + ('.%03d' % round((_sb % 1) * 1000) if _sb % 1 else '')) if _sb else ''
# MATCH_CLOCK="60+2": a real game clock (base seconds + increment) for both sides instead of a fixed time a move, and running
# out of time loses the game. Each move gets exactly what the HotFrass bot gives its engine on hivegame.com (hive-hydra's
# bestmove_time_args, and the viewer's match_budget_ms): the increment plus a tenth of the clock, less 0.4 s, never more than
# a quarter of the clock or 2 minutes, never less than 1 s, whole seconds; each side's first move within 8 s.
# (Until 9 Dec tests gave left/20 + 80 % of the increment, about half the bot's time; George: one allocator, the bot's.)
_clk = os.environ.get('MATCH_CLOCK', '')
CLOCK = tuple(float(x) for x in _clk.split('+')) if _clk else None
TIMEOUTS = [0]
def tstr(s):
    # whole seconds: Nokamute rejects fractions ("time 00:00:04.600" -> UnrecognizedCommand), 6 Dec
    return time.strftime('%H:%M:%S', time.gmtime(max(1, int(s))))
def bot_budget(left, inc, ply):
    cap = 8 if ply <= 1 else 120
    return min(max(1, int(min(inc + left / 10 - 0.4, left / 4))), cap)
def play_game(white, black, gt, opening, secs, maxply=400):
    for e in (white, black):
        e.cmd('newgame ' + gt)
    moves = []
    for m in opening:
        for e in (white, black):
            r = e.cmd('play ' + m)
            if r and r[0].startswith(('err','invalid')): raise RuntimeError(f'{r} {m}')
        moves.append(m)
    t = time.strftime('%H:%M:%S', time.gmtime(int(secs))) + ('.%03d' % round((secs % 1) * 1000) if secs % 1 else '')
    left = [CLOCK[0], CLOCK[0]] if CLOCK else None
    while True:
        st = white.cmd('validmoves')  # state check through game string
        gs = white.cmd('undo 0') if False else None
        side = len(moves) % 2
        e = white if side == 0 else black
        t0 = time.time()
        try:
            if CLOCK: r = e.cmd('bestmove time ' + tstr(bot_budget(left[side], CLOCK[1], len(moves))))
            elif DEPTH_B and e is OPPB[0]: r = e.cmd('bestmove depth %d' % DEPTH_B)
            elif DEPTH: r = e.cmd('bestmove depth %d' % DEPTH)
            elif t: r = e.cmd('bestmove time ' + (TB if (TB and e is OPPB[0]) else t))
            else: r = e.cmd('bestmove time 00:00:01')
        except EOFError as ex:
            raise EOFError(str(ex) + ' moves=' + ';'.join(moves))
        if CLOCK:
            left[side] -= time.time() - t0
            if left[side] < 0:
                TIMEOUTS[0] += 1
                return ('BlackWins' if side == 0 else 'WhiteWins'), moves  # lost on time
            left[side] += CLOCK[1]
        mv = r[-1]
        if mv.startswith('err') and 'game is over' in mv.lower():
            return 'Draw', moves  # engine applied the repetition-draw rule
        if mv.startswith(('err','invalid')): raise RuntimeError(f'bestmove {mv} after {moves}')
        res = None
        for x in (white, black):
            g = x.cmd('play ' + mv)
            if g and g[0].startswith(('err','invalid')) and 'game is over' in g[0].lower():
                return 'Draw', moves + [mv]  # one engine applied the repetition-draw rule
            if g[0].startswith(('err','invalid')): raise RuntimeError(f'{g} for {mv} after {moves}')
            res = g[0].split(';')[1]
        moves.append(mv)
        if os.environ.get('MATCH_VERBOSE'): print(len(moves), mv, res, flush=True)
        if res in ('WhiteWins', 'BlackWins', 'Draw'):
            return res, moves
        if len(moves) >= maxply:
            return 'Draw', moves

def main():
    # A queued match can be cancelled: put part of its games-file name on a line of results/skip.txt.
    try:
        tags = [t.strip() for t in open('results/skip.txt') if t.strip()]
        if any(t in os.environ.get('MATCH_GAMES', '') for t in tags):
            print('skipped (results/skip.txt)'); return
    except OSError:
        pass
    a, b, n, secs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    gt = sys.argv[5] if len(sys.argv) > 5 else 'Base+MLP'
    rng = random.Random(int(sys.argv[6]) if len(sys.argv) > 6 else 1)
    def start():
        A = Engine(a)
        # The opponent must not inherit the variant's TR_* settings (net, book, eval terms); give it its own via MATCH_OPPENV="K=V,K=V".
        saved = {k: v for k, v in os.environ.items() if k.startswith('TR_')}
        for k in saved: del os.environ[k]
        for kv in filter(None, os.environ.get('MATCH_OPPENV', '').split(',')):
            k, v = kv.split('=', 1); os.environ[k] = v
        B = Engine(b)
        OPPB[0] = B
        for kv in filter(None, os.environ.get('MATCH_OPPENV', '').split(',')):
            os.environ.pop(kv.split('=', 1)[0], None)
        os.environ.update(saved)
        for E, tag in ((A, 'A'), (B, 'B')):
            threads = os.environ.get('MATCH_THREADS_' + tag) or os.environ.get('MATCH_THREADS')
            if threads:
                E.cmd('options set Threads ' + threads)
                E.cmd('options set NumThreads ' + threads)
            # keep reference engines from pondering on the opponent's time
            E.cmd('options set BackgroundPondering False')
            E.cmd('options set PonderDuringIdle Disabled')
            E.cmd('options set RandomOpening ' + ('True' if tag == 'B' and os.environ.get('MATCH_RANDOMOPEN_B') else 'False'))  # MATCH_RANDOMOPEN_B: the opponent varies its own openings
        return A, B
    A, B = start()
    names = (os.path.basename(a), os.path.basename(b))
    score = [0.0, 0.0]; w = d = l = 0
    firsts = ['wG1','wS1','wB1','wA1','wL','wP','wM']
    seconds = ['bG1','bS1','bB1','bA1','bL','bP','bM']
    dirs = ['-wX', 'wX-', '/wX', 'wX/', '\\wX', 'wX\\']
    # MATCH_ALLOPEN="k/m": play every first-two-move opening (7 x 7 x 6 = 294) whose index % m == k, once each colour
    allopen = os.environ.get('MATCH_ALLOPEN')
    olist = None
    if allopen:
        k, m = (int(x) for x in allopen.split('/'))
        olist = [(f, s, dr) for f in firsts for s in seconds for dr in dirs]
        olist = [o for j, o in enumerate(olist) if j % m == k]
        n = 2 * len(olist)
    for i in range(n // 2):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'queue', 'NO-TESTS')):
            print('stopped: tests on hold (queue/NO-TESTS)', flush=True); break  # lets a running test be stopped from outside
        if olist is not None:
            f, s, dr = olist[i]; dr = dr.replace('wX', f)
        else:
            f = rng.choice(firsts); s = rng.choice(seconds); dr = rng.choice(dirs).replace('wX', f)
        opening = [f, f'{s} {dr}']
        extra = int(os.environ.get('MATCH_RANDPLIES', '0'))
        # MATCH_STARTS=file: each pair of games starts from the next line's moves (';'-separated), once each colour
        if os.environ.get('MATCH_STARTS'):
            sl = [x.strip() for x in open(os.environ['MATCH_STARTS']) if x.strip()]
            opening = sl[(i + int(os.environ.get('MATCH_STARTOFF', '0'))) % len(sl)].split(';'); extra = 0
        if extra:
            A.cmd('newgame ' + gt)
            for mv0 in opening:
                A.cmd('play ' + mv0)
            for _ in range(extra):
                vm = [x for x in A.cmd('validmoves')[-1].split(';') if x and x != 'pass' and not x.startswith(('wQ', 'bQ'))]
                if not vm:
                    break
                mv0 = rng.choice(sorted(vm))
                A.cmd('play ' + mv0)
                opening.append(mv0)
        if os.environ.get('MATCH_NOOPEN'):
            opening = []
        for swap in ((1,) if os.environ.get("MATCH_ASBLACK") else (0, 1)):  # MATCH_ASBLACK=1: engine A plays Black only
            white, black = (A, B) if swap == 0 else (B, A)
            try:
                res, moves = play_game(white, black, gt, opening, secs)
            except EOFError as ex:
                # The opponent crashing (e.g. Nokamute's own panic) costs only that game: restart both, don't count it.
                if a != b and (os.path.realpath(b) in str(ex) or b in str(ex)):
                    print('OPPONENT CRASHED, game not counted:', ex, 'opening', opening, flush=True)
                    for E in (A, B):
                        try: E.close()
                        except Exception: pass
                    A, B = start(); continue
                print('CRASH', ex, 'opening', opening, flush=True); raise
            if res == 'Draw': r = 0.5
            elif (res == 'WhiteWins') == (swap == 0): r = 1.0
            else: r = 0.0
            score[0] += r; score[1] += 1 - r
            w += r == 1; d += r == 0.5; l += r == 0
            open(os.environ.get('MATCH_GAMES','/tmp/games.txt'),'a').write(f'{res} {names[0]}={"W" if swap==0 else "B"} {gt};'+';'.join(moves)+'\n')
            print(f'game {2*i+swap+1}: {names[0]} as {"White" if swap==0 else "Black"}: {res} in {len(moves)} plies  | total {names[0]} {score[0]}-{score[1]} (+{w} ={d} -{l})', flush=True)
    A.close(); B.close()

main()
