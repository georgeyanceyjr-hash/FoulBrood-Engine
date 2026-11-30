"""Time 8 moves at fixed depth from a middlegame, for two settings of one env var. Same moves = same play.
usage: speedcheck.py ENGINE VAR VALUE_A VALUE_B [DEPTH]"""
import subprocess, sys, time, os
G = r"wS1;bP -wS1;wS2 wS1/;bL /bP;wQ wS2-;bA1 -bL;wA1 wS1\;bQ \bP;wP /wQ;bA1 wQ\;wS2 \bQ;bB1 bA1\;wA1 bB1-;bA2 /bB1;wM -wQ;bA2 wQ/;wB1 wS2/;bB2 bA2-;wB2 -wS2;bB2 bA2;wB2 /wS2;bB2 wQ".split(';')
def run(val):
    env = dict(os.environ, TR_BOOK='none'); env[sys.argv[2]] = val
    p = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
    def cmd(c):
        p.stdin.write(c + '\n'); p.stdin.flush(); o = []
        while True:
            l = p.stdout.readline().strip()
            if l == 'ok': return o
            o.append(l)
    while p.stdout.readline().strip() != 'ok': pass
    cmd('options set Threads 1'); cmd('newgame Base+MLP')
    for m in G: cmd('play ' + m)
    t = time.time(); mv = []
    for _ in range(8):
        m = cmd('bestmove depth %s' % (sys.argv[5] if len(sys.argv) > 5 else '8'))[-1]; mv.append(m); cmd('play ' + m)
    p.kill(); return time.time() - t, mv
ta, ma = run(sys.argv[3]); tb, mb = run(sys.argv[4])
print('%s=%s %.1fs  %s=%s %.1fs  speedup %.2fx  same moves: %s' % (sys.argv[2], sys.argv[3], ta, sys.argv[2], sys.argv[4], tb, ta / tb, ma == mb))
