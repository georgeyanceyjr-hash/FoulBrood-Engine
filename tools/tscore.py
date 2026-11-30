"""Score search configs on the turning-point suite. Target = what the 32 s search found."""
import json, glob, os, sys
ref = {}
for l in open('results/deep.jsonl'):
    p = json.loads(l); ref[(p['label'], p['which'])] = p
trouble = {k for k, p in ref.items() if p['deep']['32']['score'] <= p['deep']['2']['score'] - 150}
print('trouble points:', len(trouble), 'of', len(ref))
for f in sorted(glob.glob('results/tsuite/*.jsonl'), key=os.path.getmtime):
    seen = same = n = 0; dep = []
    for l in open(f):
        p = json.loads(l); k = (p['label'], p['which']); d = p['deep']['2']; r = ref[k]['deep']
        dep.append(d['depth'] or 0)
        if k not in trouble: continue
        n += 1
        if d['score'] is not None and d['score'] <= (r['2']['score'] + r['32']['score']) / 2: seen += 1
        if d['best'] == r['32']['best'] and r['32']['best'] != ref[k]['played']: same += 1
    dep.sort()
    print(f"{os.path.basename(f)[:-6]:8s} sees {seen:2d}/{n}  finds-32s-move {same:2d}  median depth {dep[len(dep)//2] if dep else 0}")
