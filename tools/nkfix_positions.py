"""Book rows for every position the engine was to move in, up to ply MAXPLY, in the games it did not win.
usage: nkfix_positions.py GAMES_GLOB_FILES... > rows   (env MAXPLY, SECS)"""
import sys, os
maxply = int(os.environ.get('MAXPLY', '30')); secs = os.environ.get('SECS', '60')
seen = set(); n = 0
for f in sys.argv[1:]:
    for l in open(f):
        if not l.strip(): continue
        res, who, rest = l.split(' ', 2)
        side = who.split('=')[1]
        if (side == 'W' and res == 'WhiteWins') or (side == 'B' and res == 'BlackWins'): continue
        mv = rest.strip().split(';')[1:]
        for i in range(2, min(len(mv), maxply)):  # plies 0-1 are the match's set opening
            if (i % 2 == 0) != (side == 'W'): continue
            pre = ';'.join(mv[:i])
            if pre in seen: continue
            seen.add(pre); n += 1
            print('nk%d|1|%d|%s|%s' % (n, i, pre, secs))
