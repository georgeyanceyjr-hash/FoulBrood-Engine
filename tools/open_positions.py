"""Every opening position, one per symmetry class: plies 0..MAXPLY (the side to move needs a book move in each)."""
import subprocess, sys
eng = sys.argv[1]; MAX = int(sys.argv[2])
p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env={'TR_BOOK': 'none', 'PATH': '/usr/bin'})
def read():
    out = []
    while True:
        l = p.stdout.readline().rstrip('\n')
        if l == 'ok': return out
        out.append(l)
def cmd(c):
    p.stdin.write(c + '\n'); p.stdin.flush(); return read()
read()
def canon(moves):
    cmd('newgame Base+MLP')
    for m in moves: cmd('play ' + m)
    return min(cmd('symkey %d' % t)[-1] for t in range(12))
seen = {canon([]): []}; frontier = [[]]; rows = [([], 0)]
for ply in range(MAX):
    nxt = []
    for moves in frontier:
        cmd('newgame Base+MLP')
        for m in moves: cmd('play ' + m)
        for mv in cmd('validmoves')[-1].split(';'):
            line = moves + [mv]; k = canon(line)
            if k not in seen: seen[k] = line; nxt.append(line); rows.append((line, ply + 1))
    frontier = nxt
    print('ply', ply + 1, 'new positions', len(nxt), file=sys.stderr)
for line, ply in rows:
    print(ply, ';'.join(line))
