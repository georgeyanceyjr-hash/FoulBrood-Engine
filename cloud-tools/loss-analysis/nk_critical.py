import subprocess, sys, os
ENG='/home/claude/foulbrood-engine/target/release/thoraxrex'
G=[l.split(' ',3) for l in open('nokamute-losses-1127.txt')]
# (game index 1-based, ply of our bad move 1-based, move played, move preferred by the deeper replay)
CR=[(1,27,'wG1 wB1-',None),(3,18,'bL bB1\\','bB2 bB1-'),(4,22,'bA2 bS1\\','bL bS1\\'),(5,44,'bL bS1-','bG1 /bA1'),(6,39,'wL /wA2','bG1 wS1\\'),(7,24,'bS1 bB2/','bA3 bB2-')]
def run(soft, sec):
    env=dict(os.environ, TR_BOOK='none', TR_NET='thoraxrex-net.txt', TR_POLICY='thoraxrex-policy.txt')
    if soft: env['TR_SOFT']=soft
    else: env.pop('TR_SOFT',None)
    out=[]
    for gi,ply,bad,good in CR:
        moves=G[gi-1][3].strip().split(';')[1:ply]
        inp='newgame Base+MLP\n'+''.join('play %s\n'%m for m in moves)+'options set Threads 1\nbestmove time 00:00:%02d\nexit\n'%sec
        p=subprocess.run([ENG],input=inp,capture_output=True,text=True,env=env)
        lines=[l for l in p.stdout.split('\n') if l and l!='ok']
        mv=lines[-1]
        out.append('g%d p%d: %-12s (bad %s, deeper %s)%s'%(gi,ply,mv,bad,good,'  BAD' if mv==bad else ''))
    return out
for soft in [None,'100']:
    print('TR_SOFT',soft)
    for l in run(soft,2): print('  ',l)
