"""Blunder hunt: for every game FoulBrood did not win v Nokamute (the given games-*.txt files), score each position where
FoulBrood was to move with a deep search, find where its position collapsed, and check what it should have played.
usage: blunders.py engine out.json secs_deep workers files...
Writes out.json (all games, scores per move) and prints a summary. Scores: FoulBrood's view, viewer scale (+100 = winning)."""
import json, math, os, re, subprocess, sys, tempfile
from multiprocessing import Pool

ENG, OUT, DEEP, WORKERS = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); FILES = sys.argv[5:]  # (children re-import this module: everything that runs is under main())
view = lambda s: round(100 * math.tanh(s / 666), 1)
tstr = lambda s: '00:00:%02d' % int(s) + ('.%03d' % round((s % 1) * 1000) if s % 1 else '')

class Eng:
    def __init__(self):
        self.err = tempfile.NamedTemporaryFile('w+', delete=False)
        self.p = subprocess.Popen([ENG], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, text=True, bufsize=1,
                                  env=dict(os.environ, TR_BOOK='none'))
        self.read(); self.cmd('options set Threads 1')
    def read(self):
        out = []
        while True:
            l = self.p.stdout.readline()
            if l == '': raise EOFError('engine died')
            l = l.strip()
            if l == 'ok': return out
            out.append(l)
    def cmd(self, c):
        self.p.stdin.write(c + '\n'); self.p.stdin.flush(); return self.read()
    def search(self, moves, secs):
        self.cmd('newgame Base+MLP')
        for m in moves: self.cmd('play ' + m)
        pos = self.err.tell()
        best = self.cmd('bestmove time ' + tstr(secs))[-1]
        self.err.flush(); self.err.seek(pos); found = re.findall(r'info depth (\d+) score (-?\d+)', self.err.read()); self.err.seek(0, 2)
        d, s = (int(found[-1][0]), int(found[-1][1])) if found else (0, 0)
        return best, s, d
    def close(self):
        try: self.p.kill()
        except Exception: pass

def analyse(job):
    src, res, fb, moves = job
    e = Eng(); side = 0 if fb == 'W' else 1; rows = []
    try:
        for i in range(len(moves)):
            if i % 2 != side or i < 4: continue
            best, s, d = e.search(moves[:i], DEEP)
            rows.append(dict(ply=i, played=moves[i], deep_best=best, score=s, view=view(s), depth=d))
        # the collapse: biggest fall in FoulBrood's deep score from one of its turns to the next
        drops = [(rows[k]['view'] - rows[k + 1]['view'], k) for k in range(len(rows) - 1)]
        top = sorted(drops, reverse=True)[:2]
        for fall, k in top:
            r = rows[k]; i = r['ply']
            # how good was the move it actually played? search the position after it, from the opponent's side, and negate
            _, s_after, d_after = e.search(moves[:i + 1], DEEP)
            r['played_score'] = -s_after; r['played_view'] = view(-s_after); r['fall'] = round(fall, 1)
            # what did FoulBrood see at match speed (2 s)?
            b2, s2, d2 = e.search(moves[:i], 2.0)
            r['fast_best'] = b2; r['fast_view'] = view(s2); r['fast_depth'] = d2
        return dict(src=src, result=res, fb=fb, plies=len(moves), moves=moves, rows=rows, collapses=[rows[k]['ply'] for _, k in top])
    finally:
        e.close()

def main():
    jobs = []
    for f in FILES:
        for line in open(f):
            p = line.strip().split(' ', 2)
            if len(p) < 3 or ';' not in p[2]: continue
            res, side, game = p; fb = side[-1]
            if (fb == 'W' and res == 'WhiteWins') or (fb == 'B' and res == 'BlackWins'): continue
            jobs.append((os.path.basename(f), res, fb, game.split(';')[1:]))
    print(f'{len(jobs)} games to analyse', flush=True)
    with Pool(WORKERS) as pool:
        out = []
        for g in pool.imap_unordered(analyse, jobs):
            out.append(g); r = [x for x in g['rows'] if 'fall' in x]
            c = max(r, key=lambda x: x['fall']) if r else None
            if c:
                print(f"{g['src']} FB {g['fb']} {g['result']} ({g['plies']} plies): collapse at ply {c['ply']} — played {c['played']} "
                      f"(deep: {c['played_view']:+}), best {c['deep_best']} ({c['view']:+}); at 2 s it chose {c['fast_best']} "
                      f"thinking {c['fast_view']:+} (depth {c['fast_depth']}); fall {c['fall']}", flush=True)
    json.dump(out, open(OUT, 'w'))


if __name__ == '__main__':
    main()
