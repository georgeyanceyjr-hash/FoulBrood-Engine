"""Collect the games we lost, for targeted training data.
usage: loss_data.py results_dir hivebot_games.jsonl out.jsonl
  every lost/drawn game (Nokamute test games + HotFrass online games): moves and result (1 White won, 0 Black,
  0.5 draw). Used as TR_STARTS for self-play and as input to `thoraxrex relabel`."""
import sys, json, glob, os
rdir, hb, outs = sys.argv[1:4]
games = {}
SKIP = set(filter(None, os.environ.get('LOSS_SKIP', 'Antsy,Formi').split(',')))
def add(moves, res):  # res: 1 White won, 0 Black won, 0.5 draw
    key = ';'.join(moves)
    if len(moves) >= 12: games[key] = (moves, res)
for f in glob.glob(os.path.join(rdir, 'games-*.txt')):
    for l in open(f):
        p = l.rstrip('\n').split(' ', 2)
        if len(p) < 3 or '=' not in p[1]: continue
        res, side = p[0], p[1].split('=')[1]
        if (res == 'WhiteWins' and side == 'W') or (res == 'BlackWins' and side == 'B'): continue
        if 'nokamute' not in f.lower() and not os.path.basename(f).startswith('games-nk'): continue
        add(p[2].strip().split(';')[1:], {'WhiteWins': 1, 'BlackWins': 0}.get(res, 0.5))
for l in open(hb):
    g = json.loads(l)
    if g.get('bot') != 'HotFrass' or g.get('result') not in ('White won', 'Black won', 'Draw'): continue
    won = (g['result'] == 'White won' and g['white'] == 'HotFrass') or (g['result'] == 'Black won' and g['black'] == 'HotFrass')
    opp = g['black'] if g['white'] == 'HotFrass' else g['white']
    if opp in SKIP: continue  # far stronger bots: their wins teach less than losses to near-equal opponents
    if not won: add(list(g['moves']), {'White won': 1, 'Black won': 0}.get(g['result'], 0.5))
with open(outs, 'w') as f:
    for moves, res in games.values(): f.write(json.dumps({'gt': 'Base+MLP', 'moves': moves, 'result': res}, separators=(',', ':')) + '\n')
print(len(games), 'lost games')
