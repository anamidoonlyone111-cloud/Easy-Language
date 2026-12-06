# -*- coding: utf-8 -*-
import json, re, math
from collections import Counter, defaultdict
from wordfreq import zipf_frequency
from assemble import (classify, emoji_for, ok_ar, INFL, PROPER, AR, DIAC)
import tr_google as tg

TARGET_N = 10000
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
g = json.load(open('gcache.json'))
opus = json.load(open('opus_examples2.json'))

recs, seen = [], set()
for f in ('kaikki_data.jsonl','kaikki_data2.jsonl','kaikki_data3.jsonl'):
    for line in open(f, encoding='utf-8'):
        r = json.loads(line)
        if r['w'] in seen: continue
        seen.add(r['w']); recs.append(r)
print('records', len(recs))

BAD_EX = re.compile(r"\b(i|me|my|mine|you|your|yours|we|our|us|he|she|it|they|them|his|her|their|dear|sir|madam|buddy|pal|guy|guys|damn|hell|crap|shit|fuck|sex|kill|murder|god|jesus|christ|president|doctor|honey|baby|mom|dad|mum|mr|mrs|ms|detective|officer|agent|captain|sarge|boss|sorry|okay|ok|yeah|wow|listen|wait|please|thanks|thank|hello|hi|bye|huh|hmm|uh|um)\b")
def ex_ok(en, ar, w):
    en = en.strip(); ar = ar.strip()
    if not (20 <= len(en) <= 80): return False
    if not (10 <= len(ar) <= 150): return False
    if not AR.search(ar) or re.search(r'[A-Za-z]{3,}', ar): return False
    if '...' in en or '…' in en or '"' in en or '-' in en[:2]: return False
    if BAD_EX.search(en.lower()): return False
    if not re.search(r'\b' + re.escape(w) + r'\b', en.lower()): return False
    if not re.search(r'[.!?]$', en): return False
    return True

# 1) معاني عربية للمرشحين
cand = []
for r in recs:
    w = r['w']
    if w in existing: continue
    if not re.fullmatch(r'[a-z]{3,15}', w): continue
    if r['pos'] in ('name', 'phrase'): continue
    gl = (r['gloss'] or '').strip()
    if INFL.match(gl.lower()): continue
    if PROPER.search(gl): continue
    o = opus.get(w)
    if not o: continue
    if not ex_ok(o['en'], o['ar'], w): continue
    cand.append(r)
print('candidates after structural filters', len(cand))

need = []
for r in cand:
    ok = any(ok_ar(DIAC.sub('', c).strip(' .،,')) for c in (r['ar'] or []))
    if not ok and not ok_ar((g.get(r['w']) or '').strip(' .،,')): need.append(r['w'])
print('meanings to translate', len(need), flush=True)
if need:
    tg.translate_many(need, 'word', chunk=25, workers=12, progress=False); tg.save(); g.update(tg.cache)

rows = []
for r in cand:
    w = r['w']
    ar = None
    for c in (r['ar'] or []):
        c2 = DIAC.sub('', c).strip(' .،,')
        if ok_ar(c2): ar = c2; break
    if not ar:
        a = (g.get(w) or '').strip(' .،,')
        if ok_ar(a): ar = a
    if not ar: continue
    o = opus[w]
    cat = classify(w, r['gloss'], r['pos'])
    rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                 'gloss': r['gloss'] or '', 'en': o['en'].strip(), 'exar': o['ar'].strip(),
                 'cat': cat, 'emoji': emoji_for(w, r['gloss'], cat),
                 'zipf': zipf_frequency(w, 'en')})
print('rows with meaning+example', len(rows))
print(Counter(r['cat'] for r in rows).most_common())

# 2) اختيار متوازن لكل المجالات
bycat = defaultdict(list)
for r in rows: bycat[r['cat']].append(r)
for k in bycat: bycat[k].sort(key=lambda x: -x['zipf'])
supply = {k: len(v) for k, v in bycat.items()}
wtsum = sum(v ** 0.75 for v in supply.values())
quota = {k: max(45, int(TARGET_N * (v ** 0.75) / wtsum)) for k, v in supply.items()}
print('quota total', sum(quota.values()))
sel = []
for k, v in bycat.items():
    sel.extend(v[:quota[k]])
print('selected', len(sel))
if len(sel) < TARGET_N:
    chosen = set((r['w'] for r in sel))
    rest = sorted([r for r in rows if r['w'] not in chosen], key=lambda x: -x['zipf'])
    sel.extend(rest[:TARGET_N - len(sel)])
sel = sorted(sel, key=lambda r: (r['cat'], -r['zipf']))
print('final', len(sel), '| categories', len(set(r['cat'] for r in sel)))
print(Counter(r['cat'] for r in sel).most_common())
json.dump(sel, open('selected_10k.json', 'w'), ensure_ascii=False)
