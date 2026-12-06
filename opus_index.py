# -*- coding: utf-8 -*-
"""Index OPUS ar-en sentence pairs: for each missing-target word keep the best (short) example pair."""
import json, re, os, glob
from collections import defaultdict

missing = set(json.load(open('missing_words.json'))) if os.path.exists('missing_words.json') else set()
if not missing:
    rows = json.load(open('rows_v2.json'))
    ex = json.load(open('final_examples.json'))
    have = set(r['w'] for r in rows)
    recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
    recs += [json.loads(l) for l in open('kaikki_data2.jsonl', encoding='utf-8')]
    targets = [r['w'] for r in recs]
    missing = set(w for w in targets if w not in have)
    json.dump(sorted(missing), open('missing_words.json','w'))
print('missing words', len(missing))

EN_OK = re.compile(r'^[A-Za-z][A-Za-z ,.\'?!;:-]*$')
def good_en(s):
    s = s.strip()
    if not (14 <= len(s) <= 90): return False
    if not EN_OK.match(s): return False
    if re.search(r'\b[A-Z][a-z]+', s[1:]): return False
    return True
def good_ar(s):
    s = s.strip()
    return 8 <= len(s) <= 120 and re.search(r'[\u0600-\u06FF]', s) and not re.search(r'[A-Za-z]{3,}', s)

best = {}
files = sorted(glob.glob('/tmp/opa/*.ar-en.en'))
for f in files:
    base = f[:-3]
    fa, fe = base + '.ar', base + '.en'
    with open(fe, encoding='utf-8', errors='ignore') as E, open(fa, encoding='utf-8', errors='ignore') as A:
        for e, a in zip(E, A):
            if not good_en(e): continue
            if not good_ar(a): continue
            toks = set(re.findall(r"[a-z']+", e.lower()))
            hit = toks & missing
            if not hit: continue
            if len(hit) > 2: continue
            sc = 0
            if 25 <= len(e) <= 60: sc += 3
            if len(hit) == 1: sc += 2
            if re.search(r'[.!?]$', e.strip()): sc += 1
            for w in hit:
                cur = best.get(w)
                if cur is None or sc > cur[0]:
                    best[w] = (sc, e.strip(), a.strip())
    print('processed', os.path.basename(f), 'hits so far', len(best), flush=True)
json.dump({w: {'en': v[1], 'ar': v[2]} for w, v in best.items()}, open('opus_examples.json','w'), ensure_ascii=False)
print('opus examples for', len(best), 'missing words')
