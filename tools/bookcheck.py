"""15 Dec: Black's 3rd move after 1.wP bG1 2.wA1 (Hammerhead's line). Each candidate searched SECS s on 8 threads, no book;
the score is for White (to move): lower is better for Black. usage: bookcheck.py ENGINE SECS"""
import subprocess, sys, time
BASE = ['wP', 'bG1 wP\\', 'wA1 -wP']
C = ['bP bG1\\', 'bB1 bG1\\', 'bB1 bG1-', 'bB1 /bG1', 'bA1 /bG1', 'bA1 bG1\\', 'bM bG1\\', 'bM bG1-', 'bQ bG1-', 'bL bG1\\']
eng, secs = sys.argv[1], int(sys.argv[2])
p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
def rd():
    L = []
    while True:
        l = p.stdout.readline().rstrip('\n')
        if l == 'ok' or l == '': return L
        L.append(l)
def c(x): p.stdin.write(x + '\n'); p.stdin.flush(); return rd()
rd(); c('options set Threads 8')
for m in C:
    c('newgame Base+MLP')
    for x in BASE + [m]: c('play ' + x)
    t = time.time(); out = c('bestmove time 00:00:%02d' % secs)
    fin = [l for l in out if 'kind=final' in l]
    f = dict(kv.split('=', 1) for kv in fin[-1].split(';')[1:] if '=' in kv) if fin else {}
    print('%-10s White replies %-10s score %6s depth %s | %.0fs' % (m, out[-1], f.get('score', '?'), f.get('depth', '?'), time.time() - t), flush=True)
