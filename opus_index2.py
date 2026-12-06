# -*- coding: utf-8 -*-
"""Index OpenSubtitles ar-en pairs for example sentences of dictionary candidates."""
import json, re, os, sys

cands = [w for w, z in json.load(open('cands.json'))]
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
targets = set(w for w in cands if w not in existing)
print('target words', len(targets), flush=True)

prev = {}
if os.path.exists('opus_examples.json'):
    prev = {w: (5, v['en'], v['ar']) for w, v in json.load(open('opus_examples.json')).items()}

EN_OK = re.compile(r"^[A-Za-z][A-Za-z ,.'?!;:\-]*$")
def good_en(s):
    s = s.strip()
    if not (14 <= len(s) <= 85): return False
    if not EN_OK.match(s): return False
    if re.search(r'\b[A-Z][a-z]+', s[1:]): return False
    if s.count(',') > 2: return False
    return True
def good_ar(s):
    s = s.strip()
    if not (8 <= len(s) <= 110): return False
    if not re.search(r'[\u0600-\u06FF]', s): return False
    if re.search(r'[A-Za-z]{3,}', s): return False
    return True

best = dict(prev)
base = '/home/user/.cache/opus/OpenSubtitles.ar-en'
n = 0
with open(base + '.en', encoding='utf-8', errors='ignore') as E, open(base + '.ar', encoding='utf-8', errors='ignore') as A:
    for e, a in zip(E, A):
        n += 1
        if n % 2000000 == 0: print('lines', n, 'hits', len(best), flush=True)
        if not (14 <= len(e.strip()) <= 85): continue
        toks = set(re.findall(r"[a-z']+", e.lower())) & targets
        if not toks or len(toks) > 2: continue
        if not good_en(e) or not good_ar(a): continue
        s = e.strip(); ar = a.strip()
        sc = 0
        if 25 <= len(s) <= 60: sc += 3
        elif 20 <= len(s) <= 70: sc += 2
        if len(toks) == 1: sc += 2
        if re.search(r'[.!?]$', s): sc += 1
        if '...' in s or '…' in s: sc -= 2
        if s[0].isupper(): sc += 1
        for w in toks:
            cur = best.get(w)
            if cur is None or sc > cur[0]:
                best[w] = (sc, s, ar)
print('total', n, 'hits', len(best), flush=True)
json.dump({w: {'en': v[1], 'ar': v[2], 'sc': v[0]} for w, v in best.items()}, open('opus_examples2.json', 'w'), ensure_ascii=False)
print('saved')
