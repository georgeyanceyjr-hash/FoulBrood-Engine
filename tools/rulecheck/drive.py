import subprocess, json, sys, random
from concurrent.futures import ThreadPoolExecutor
ENG=sys.argv[1]
def fbdump(moves, gid, rand=0, seed=0, shuffle=0):
    fav=[None,None]
    p=subprocess.Popen([ENG],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env={'TR_BOOK':'none',**({'TR_FASTREP':'1'} if __import__('os').environ.get('FASTREP') else {})},bufsize=1)
    def cmd(c):
        p.stdin.write(c+'\n'); p.stdin.flush(); out=[]
        while True:
            l=p.stdout.readline()
            if not l: return out
            l=l.rstrip('\n')
            if l=='ok': return out
            out.append(l)
    while True:
        l=p.stdout.readline()
        if not l or l.strip()=='ok': break
    cmd('newgame Base+MLP')
    fb=[]; rng=random.Random(seed); mv=list(moves); k=0
    status='InProgress'
    while True:
        vm=cmd('validmoves'); v=vm[-1] if vm else ''
        valid=[x for x in v.split(';') if x] if status=='InProgress' else []
        fb.append({'k':k,'status':status,'valid':valid})
        if status!='InProgress': break
        if rand:
            if k>=rand or not valid: break
            pool=valid
            if shuffle and k>=shuffle:
                side=k%2
                if fav[side] is None or not any(x.split()[0]==fav[side] for x in valid):
                    cands=sorted(set(x.split()[0] for x in valid if x!='pass'))
                    fav[side]=rng.choice(cands) if cands else None
                pool=[x for x in valid if x.split()[0]==fav[side]] or valid
            m=rng.choice(pool); mv.append(m)
        else:
            if k>=len(mv): break
            m=mv[k]
        r=cmd('play '+m)
        if not r or not r[-1].startswith('Base+MLP;'): fb.append({'k':k+1,'status':'ERR '+(r[-1] if r else '?'),'valid':[]}); break
        status=r[-1].split(';')[1]; k+=1
    p.stdin.write('exit\n'); p.stdin.flush(); p.wait()
    return {'id':gid,'moves':mv[:k],'tq':True,'fb':fb}
jobs=[]
for l in open('/mnt/user-data/uploads/georgeyancey/Documents/Codex/FoulBroodData/hivegame-bot/games.jsonl'):
    g=json.loads(l)
    if g['moves']: jobs.append((g['moves'],'hg-'+g['id'],0,0))
for i,l in enumerate(open('/mnt/user-data/uploads/georgeyancey/Documents/Codex/ThoraxRex/results/allg_tmp.txt')):
    if l.strip(): jobs.append((l.strip().split(';')[1:],f'test-{i}',0,0))
if len(sys.argv)>3 and sys.argv[3]=='shuffle':
    jobs=[([],f'shuf-{i}',400,i,24+i%30) for i in range(int(sys.argv[4]) if len(sys.argv)>4 else 0, int(sys.argv[2]))]
else:
    for i in range(int(sys.argv[2])): jobs.append(([],f'rand-{i}',220,i))
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(lambda j: fbdump(*j), jobs):
        print(json.dumps(r),flush=True)
