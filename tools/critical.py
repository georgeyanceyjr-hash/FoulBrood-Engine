"""Find where lost games went wrong. usage: critical.py engine input.tsv secs shard nshards out.jsonl
input lines: label<TAB>ourside(W/B)<TAB>Base+MLP;m1;m2;...
For every position where our side is to move (from ply 4), a long search: its score (our view) and best move,
next to the move actually played."""
import sys, os, json, re, threading, queue, subprocess
eng, inp, secs, shard, nsh, outp = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
t = '00:00:%02d' % int(secs)
lines = [l.rstrip('\n').split('\t') for l in open(inp) if l.strip()]
lines = [l for i, l in enumerate(lines) if i % nsh == shard]
p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
errq = queue.Queue()
threading.Thread(target=lambda: [errq.put(l) for l in p.stderr], daemon=True).start()
def cmd(c):
    p.stdin.write(c + '\n'); p.stdin.flush(); out = []
    while True:
        l = p.stdout.readline()
        if l == '': raise EOFError('engine died')
        l = l.strip()
        if l == 'ok': return out
        out.append(l)
def read_ok():
    out = []
    while True:
        l = p.stdout.readline().strip()
        if l == 'ok': return out
        out.append(l)
read_ok()
cmd('options set Threads 1')
out = open(outp, 'a')
for label, side, game in lines:
    g = game.split(';'); gt, mv = g[0], g[1:]
    cmd('newgame ' + gt)
    rows = []
    for k, m in enumerate(mv):
        s = 'W' if k % 2 == 0 else 'B'
        if s == side and k >= 4:
            while not errq.empty(): errq.get()
            best = cmd('bestmove time ' + t)[-1]
            import time; time.sleep(0.05)
            score = depth = None
            while not errq.empty():
                l = errq.get()
                if l.startswith('FoulBroodScore v2') and 'kind=final' in l:
                    d = dict(x.split('=', 1) for x in l.split(';')[1:] if '=' in x)
                    score = int(d.get('score', 0)); depth = int(d.get('depth', 0))
            rows.append({'ply': k + 1, 'played': m, 'best': best, 'score': score, 'depth': depth})
        r = cmd('play ' + m)
        if r and r[0].startswith(('err', 'invalid')): rows.append({'error': r[0], 'ply': k + 1}); break
    out.write(json.dumps({'label': label, 'side': side, 'game': game, 'rows': rows}) + '\n'); out.flush()
    print(label, len(rows), flush=True)
cmd('exit') if False else p.kill()
