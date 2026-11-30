"""For each game, the ply where the engine first had no book move on its own turn."""
import subprocess, sys, json, threading, queue
eng=sys.argv[1]; games=[l.rstrip('\n') for l in open(sys.argv[2]) if l.strip()]
p=subprocess.Popen([eng],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
eq=queue.Queue(); threading.Thread(target=lambda:[eq.put(l) for l in p.stderr],daemon=True).start()
def cmd(c):
    p.stdin.write(c+'\n'); p.stdin.flush(); o=[]
    while True:
        l=p.stdout.readline().strip()
        if l=='ok': return o
        o.append(l)
while p.stdout.readline().strip()!='ok': pass
cmd('options set ReportFoulBroodScores True'); cmd('options set Threads 1')
for g in games:
    res, who, rest = g.split(' ',2)
    side=who.split('=')[1]; parts=rest.split(';'); gt=parts[0]; mv=parts[1:]
    cmd('newgame '+gt); leave=None
    for i,m in enumerate(mv):
        mine = (i%2==0)==(side=='W')
        if mine and i>=2:
            while not eq.empty(): eq.get()
            b=cmd('bestmove depth 1')[-1]
            import time; time.sleep(0.01)
            hit=False
            while not eq.empty():
                l=eq.get()
                if 'kind=final' in l and 'score=0;' in l and 'depth=1' in l: hit=True
            # depth-1 search can also score 0; double-check: book move differs run to run only if several; accept
            if not hit: leave=i; break
        cmd('play '+m)
    print(json.dumps(dict(res=res,side=side,plies=len(mv),leave=leave,opening=mv[:(leave or 0)+1])),flush=True)
