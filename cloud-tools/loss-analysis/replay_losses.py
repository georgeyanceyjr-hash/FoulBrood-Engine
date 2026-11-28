import subprocess, sys, math, re
ENG='/home/claude/foulbrood-engine/target/release/thoraxrex'
SEC=int(sys.argv[1]) if len(sys.argv)>1 else 3
env=dict(TR_BOOK='none', TR_NET='/home/claude/nkloss/thoraxrex-net.txt', TR_POLICY='/home/claude/nkloss/thoraxrex-policy.txt', PATH='/usr/bin:/bin')
class E:
    def __init__(s):
        s.p=subprocess.Popen([ENG],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env=env); s.r()
        s.c('options set Threads 4')
    def r(s):
        L=[]
        while True:
            l=s.p.stdout.readline().rstrip('\n')
            if l=='ok': return L
            L.append(l)
    def c(s,x): s.p.stdin.write(x+'\n'); s.p.stdin.flush(); return s.r()
def view(score, white_to_move):  # viewer scale, White's perspective
    s=score if white_to_move else -score
    return round(100*math.tanh(s/666))
e=E()
for gi,line in enumerate(open('nokamute-losses-1127.txt')):
    f,res,who,game=line.split(' ',3)
    us='w' if who.endswith('W') else 'b'
    moves=game.strip().split(';')[1:]
    e.c('newgame Base+MLP')
    print('\n=== game %d (%s) we are %s, %s, %d plies' % (gi+1, f[-6:-4], 'White' if us=='w' else 'Black', res, len(moves)))
    prev=None
    for ply,mv in enumerate(moves):
        side='w' if ply%2==0 else 'b'
        out=e.c('bestmove time 00:00:%02d'%SEC)
        fin=[l for l in out if 'kind=final' in l]
        sc=int(re.search(r'score=(-?\d+)',fin[-1]).group(1)) if fin else None
        best=out[-1]
        v=view(sc, side=='w') if sc is not None else None
        tag=''
        if side==us and best!=mv: tag='  <- we played %s, engine now prefers %s' % (mv, best)
        print('%2d %s %-14s eval %4s%s' % (ply+1, side, mv, v, tag))
        o=e.c('play '+mv)
        if o and o[-1].startswith('err'): print('ERR',o); break
