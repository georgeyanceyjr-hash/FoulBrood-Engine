"""Book v10b: keep the base book (v8) as it is and add v10's engine moves only where the base has no move.
usage: book_fill.py ENGINE BASEBOOK V10BOOK V9BOOK POSITIONS OUT
The v10 book is v9 plus new entries; the new entries are the lines in v10 that are not in v9. A new entry is
dropped when the base book already covers its position in any of the 12 orientations."""
import subprocess, sys
eng, basef, v10f, v9f, posf, out = sys.argv[1:7]
lines = lambda f: [l.rstrip('\n') for l in open(f) if l.strip() and not l.startswith('#')]
base = lines(basef); basekeys = {l.split(' ', 1)[0] for l in base}
new = {l.split(' ', 1)[0]: l for l in set(lines(v10f)) - set(lines(v9f))}
p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
def r():
    L = []
    while True:
        l = p.stdout.readline()
        if not l: raise RuntimeError('engine closed')
        l = l.rstrip('\n')
        if l == 'ok': return L
        L.append(l)
def c(x): p.stdin.write(x + '\n'); p.stdin.flush(); return r()
r()
keep, dropped = [], 0
for row in (l.split('|') for l in lines(posf)):
    pre = row[3]
    c('newgame Base+MLP')
    for m in [m for m in pre.split(';') if m]: c('play ' + m)
    k = c('key')[-1]
    if k not in new: continue
    ks = [c('symkey %d' % t)[-1] for t in range(12)]
    if basekeys.intersection(ks): dropped += 1; continue
    keep.append(new.pop(k))
open(out, 'w').write('\n'.join(['#name Book'] + base + keep) + '\n')
print('base lines %d, added %d engine moves, %d already in the base, %d new lines not matched' % (len(base), len(keep), dropped, len(new)))
