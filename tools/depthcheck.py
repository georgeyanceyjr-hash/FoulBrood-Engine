"""How deep Nokamute and FoulBrood get in 2 seconds on this Mac (1 and 4 threads), on positions from real games.
usage: depthcheck.py nokamute foulbrood out.txt"""
import glob, os, random, re, statistics, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uhp import Engine

NK, FB, OUT = sys.argv[1:4]
errdir = os.path.abspath('results/depthcheck-err'); os.makedirs(errdir, exist_ok=True)
games = []
for f in sorted(glob.glob('results/games-nkQ29-*.txt')):
    for line in open(f):
        p = line.strip().split(' ', 2)
        if len(p) == 3 and ';' in p[2]:
            games.append(p[2].split(';')[1:])
random.seed(7); random.shuffle(games)
pos = []
for g in games:
    for ply in (8, 16, 24, 32):
        if len(g) > ply + 2:
            pos.append(g[:ply])
    if len(pos) >= 24:
        break
lines = [f'{len(pos)} positions (plies 8-32) from the q29 v Nokamute games']

def setup(e, moves, threads):
    e.cmd('options set Threads %d' % threads); e.cmd('options set NumThreads %d' % threads)
    e.cmd('newgame Base+MLP')
    for m in moves:
        e.cmd('play ' + m)

for threads in (1, 4):
    e = Engine(NK); reach = []; times = {}
    for moves in pos:
        setup(e, moves, threads); best = 0; t0 = time.time()
        for d in range(3, 12):
            s = time.time(); e.cmd('bestmove depth %d' % d); dt = time.time() - s
            times.setdefault(d, []).append(dt)
            if time.time() - t0 <= 2.0:
                best = d
            if dt > 6:
                break
        reach.append(best)
    e.close()
    lines.append(f'Nokamute, {threads} thread(s): depth reached in 2 s (iterative, from depth 3): median {statistics.median(reach)}, '
                 f'min {min(reach)}, max {max(reach)}; depth 7 within 2 s in {sum(r >= 7 for r in reach)}/{len(reach)} positions')
    lines.append('  median time per depth step: ' + ', '.join(f'd{d} {statistics.median(v):.2f}s' for d, v in sorted(times.items()) if len(v) >= len(pos) // 2))

os.environ['TR_BOOK'] = 'none'; os.environ['MATCH_ERRDIR'] = errdir
for threads in (1, 4):
    e = Engine(FB); depths = []
    for moves in pos:
        setup(e, moves, threads); e.cmd('bestmove time 00:00:02'); e.errf.flush()
        found = re.findall(r'info depth (\d+)', open(e.errf.name).read())
        if found:
            depths.append(int(found[-1]))
    e.close()
    if depths:
        lines.append(f'FoulBrood, {threads} thread(s), 2 s: depth median {statistics.median(depths)}, min {min(depths)}, max {max(depths)}')
open(OUT, 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
