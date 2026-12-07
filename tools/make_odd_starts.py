"""Start positions for odd-opening self-play: every game FoulBrood played v Nokamute (all games-nk*.txt) whose first
piece is not a Grasshopper (Spider, Beetle, Ant, Ladybug, Pillbug, Mosquito first), plus every game it did not win,
any opening, five times over. Writes the TR_STARTS format: {"gt":..., "moves":[...]} per line."""
import glob, json, sys
out = sys.argv[1]; odd = lost = 0; lines = []
for f in sorted(glob.glob('results/games-nk*.txt')):
    for line in open(f):
        p = line.strip().split(' ', 2)
        if len(p) < 3 or ';' not in p[2]:
            continue
        res, side, game = p
        parts = game.split(';'); gt, moves = parts[0], parts[1:]
        if len(moves) < 12:
            continue
        won = (side.endswith('=W') and res == 'WhiteWins') or (side.endswith('=B') and res == 'BlackWins')
        rec = json.dumps({'gt': gt, 'moves': moves}, separators=(',', ':'))
        if not won:
            lines += [rec] * 5; lost += 1
        elif not moves[0].startswith('wG'):
            lines.append(rec); odd += 1
open(out, 'w').write('\n'.join(lines) + '\n')
print(f'{odd} odd-opening games, {lost} non-wins (x5): {len(lines)} starts')
