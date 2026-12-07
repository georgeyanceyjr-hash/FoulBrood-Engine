"""Re-search turning points with more time. usage: deep.py engine points.jsonl secs,secs,... shard nshards out.jsonl"""
import sys, json, threading, queue, subprocess, time
eng, inp, times, shard, nsh, outp = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(',')], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
pts=[json.loads(l) for i,l in enumerate(open(inp)) if i % nsh == shard]
p=subprocess.Popen([eng],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
errq=queue.Queue(); threading.Thread(target=lambda:[errq.put(l) for l in p.stderr],daemon=True).start()
def cmd(c):
    p.stdin.write(c+'\n'); p.stdin.flush(); out=[]
    while True:
        l=p.stdout.readline()
        if l=='': raise EOFError('engine died')
        l=l.strip()
        if l=='ok': return out
        out.append(l)
while p.stdout.readline().strip()!='ok': pass
cmd('options set Threads 1')
out=open(outp,'a')
for pt in pts:
    g=pt['game'].split(';'); gt,mv=g[0],g[1:]
    res={}
    for s in times:
        cmd('newgame '+gt)
        for m in mv[:pt['ply']-1]: cmd('play '+m)
        while not errq.empty(): errq.get()
        best=cmd('bestmove time %02d:%02d:%02d' % (int(s)//3600, int(s)%3600//60, int(s)%60))[-1]; time.sleep(0.05)
        score=depth=None
        while not errq.empty():
            l=errq.get()
            if l.startswith('FoulBroodScore v2') and 'kind=final' in l:
                d=dict(x.split('=',1) for x in l.split(';')[1:] if '=' in x); score=int(d.get('score',0)); depth=int(d.get('depth',0))
        res[str(int(s))]=dict(best=best,score=score,depth=depth)
    pt['deep']=res; out.write(json.dumps(pt)+'\n'); out.flush(); print(pt['label'],pt['which'],flush=True)
p.kill()
