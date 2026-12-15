"""15 Dec: find the book line that answers 1.wP bG1 2.wA1 (Hammerhead's line) with 3...bP, and make book v13b with
3...bM on the same square (the engine's choice at depth 14, 30 s: 291 against bP's 313 for White). usage: bookpatch13b.py ENGINE BOOK OUT"""
import re, subprocess, sys, os, tempfile
eng, book, out = sys.argv[1:4]
L = open(book).read().split('\n')
cand = [i for i, l in enumerate(L) if re.match(r'^[0-9a-f]{16} \d+ bP [-/\\]?bG1[-/\\]?$', l)]
POS = ['wP', 'bG1 wP\\', 'wA1 -wP']
def ask(lines):
    fd, path = tempfile.mkstemp(suffix='.txt'); os.write(fd, '\n'.join(lines).encode()); os.close(fd)
    cmd = 'newgame Base+MLP\n' + ''.join('play %s\n' % m for m in POS) + 'bestmove time 00:00:01\nexit\n'
    r = subprocess.run([eng], input=cmd, capture_output=True, text=True, env=dict(os.environ, TR_BOOK=path)).stdout.split('\n')
    os.unlink(path)
    moves = [l for l in r if re.match(r'^[wb][A-Z]\d? ', l) or re.match(r'^[wb][A-Z]\d?$', l)]
    return moves[-1] if moves else '?'
def with_m(idx):
    c = list(L)
    for i in idx: c[i] = c[i].replace(' bP ', ' bM ')
    return c
print('book now plays', ask(L), 'from', len(cand), 'candidate lines')
s = cand
while len(s) > 1:
    h = s[:len(s) // 2]
    s = h if ask(with_m(h)).startswith('bM') else s[len(s) // 2:]
if not s or not ask(with_m(s)).startswith('bM'):
    print('not found'); sys.exit(0)
new = with_m(s)
open(out, 'w').write('\n'.join(new))
print('line %d: %s  ->  %s' % (s[0] + 1, L[s[0]], new[s[0]]))
print('v13b plays', ask(new))
