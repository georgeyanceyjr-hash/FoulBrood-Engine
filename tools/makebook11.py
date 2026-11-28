"""Book v11: a new book from scratch. Every move in it is the engine's own deep search of that position.
usage: makebook11.py ENGINE POSITIONS OUT [WORKERS]
POSITIONS rows: priority|seconds|times seen|ply|moves before|why (see tools/book11-positions.txt).
The same position in any of its 12 orientations is searched once, at its first row (the rows are in priority order).
Results are written as they come (OUT.partial), so a stopped build keeps what it has; OUT is written at the end.
Run with TR_BOOK=none (the engine must not use a book while it makes one) and TR_POLICY set; 2 threads per worker."""
import subprocess, sys, threading, queue, time
eng, posf, out = sys.argv[1:4]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 4


class UHP:
    def __init__(s):
        s.p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        s.read(); s.cmd('options set Threads 2')

    def read(s):
        lines = []
        while True:
            l = s.p.stdout.readline()
            if not l: raise RuntimeError('engine closed')
            l = l.rstrip('\n')
            if l == 'ok': return lines
            lines.append(l)

    def cmd(s, c):
        s.p.stdin.write(c + '\n'); s.p.stdin.flush(); return s.read()


rows = [l.rstrip('\n').split('|') for l in open(posf) if l.strip() and not l.startswith('#')]
todo = queue.Queue()
for i, r in enumerate(rows): todo.put((i, r))
lock = threading.Lock(); claimed = set(); done = [0]; skipped = [0]; t0 = time.time()
import os
new = not os.path.exists(out + '.partial') or os.path.getsize(out + '.partial') == 0
partial = open(out + '.partial', 'a')
if new: partial.write('#name Book\n')
results = []


def work():
    e = UHP()
    while True:
        try: i, (prio, sec, n, ply, pre, why) = todo.get_nowait()
        except queue.Empty: return
        try:
            e.cmd('newgame Base+MLP')
            for m in [m for m in pre.split(';') if m]: e.cmd('play ' + m)
            k = e.cmd('key')[-1]; canon = min(e.cmd('symkey %d' % t)[-1] for t in range(12))
            with lock:
                if canon in claimed: skipped[0] += 1; continue
                claimed.add(canon)
            sec = int(sec)
            mv = e.cmd('bestmove time 00:%02d:%02d' % (sec // 60, sec % 60))[-1]
            if not mv or mv.startswith('err'): raise RuntimeError(mv)
            with lock:
                results.append((int(prio), int(n), k, mv))
                partial.write('%s 1000 %s\n' % (k, mv)); partial.flush()
                done[0] += 1
                print('%d searched, %d duplicates | %s %s %s -> %s (%ds)' % (done[0], skipped[0], why, ply, pre, mv, time.time() - t0), flush=True)
        except Exception as x:
            print('skip', pre, x, flush=True)
            try: e.p.kill()
            except Exception: pass
            e = UHP()


threads = [threading.Thread(target=work) for _ in range(workers)]
for t in threads: t.start()
for t in threads: t.join()
with open(out, 'w') as o:
    o.write('#name Book\n')
    for prio, n, k, mv in sorted(results): o.write('%s 1000 %s\n' % (k, mv))
print('book v11: %d positions, %d duplicates skipped, %.1f h' % (len(results), skipped[0], (time.time() - t0) / 3600))
