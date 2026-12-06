# -*- coding: utf-8 -*-
import json, time, urllib.request, concurrent.futures as cf, re, sys
cands = [w for w,z in json.load(open('cands.json'))]
located = set(json.load(open('located.json')))
# top words that have a usable example (target selection for the test)
targets = [w for w in cands[:3000] if w in located][:200]
print('test targets', len(targets))

BASE = "https://kaikki.org/dictionary/English/meaning/{a}/{ab}/{w}.jsonl"
def fetch(w):
    url = BASE.format(a=w[0], ab=w[:2], w=w)
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'lughaty-dict/1.0'})
        data = urllib.request.urlopen(req, timeout=25).read().decode('utf-8')
    except Exception as e:
        return w, None
    return w, data

t0 = time.time(); results = {}
with cf.ThreadPoolExecutor(max_workers=20) as ex:
    for w, data in ex.map(fetch, targets):
        results[w] = data
el = time.time()-t0
ok = sum(1 for v in results.values() if v)
print(f'{ok}/{len(targets)} fetched in {el:.1f}s  => est. for 10000 words: {el/len(targets)*10000/60:.1f} min')

def arabic_of(w, data):
    if not data: return None
    best = []
    for line in data.strip().split('\n'):
        try: r = json.loads(line)
        except: continue
        for t in r.get('translations') or []:
            if t.get('code') == 'ar':
                word = (t.get('word') or '').strip()
                if word: best.append(word)
    return best

cov = 0; samples = []
for w, d in list(results.items())[:60]:
    ar = arabic_of(w, d)
    if ar:
        cov += 1
        if len(samples) < 12: samples.append((w, ar[:3]))
print('arabic coverage in sample:', cov)
for s in samples: print(' ', s)
