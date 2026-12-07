"""Start positions for blunder-focused self-play: every game FoulBrood did not win v Nokamute (blunder hunt, results/
blunders.json), cut a few moves after its collapse so the self-play starts on the way into that position. Games where it
clearly missed a better move count five times. usage: make_blunder_starts.py blunders.json out.jsonl"""
import json, sys
G = json.load(open(sys.argv[1])); lines = []; missed = 0
for g in G:
    r = [x for x in g['rows'] if 'fall' in x]
    if not r: continue
    c = max(r, key=lambda x: x['fall']); cut = min(len(g['moves']), c['ply'] + 4)
    if cut < 12: continue  # the self-play starts need a game of 12+ moves
    rec = json.dumps({'gt': 'Base+MLP', 'moves': g['moves'][:cut]}, separators=(',', ':'))
    k = 5 if (c['view'] - c['played_view'] >= 25 and c['view'] > -40) else 1
    missed += k == 5; lines += [rec] * k
open(sys.argv[2], 'w').write('\n'.join(lines) + '\n')
print(f'{len(G)} games, {missed} with a clear missed move (x5): {len(lines)} starts')
