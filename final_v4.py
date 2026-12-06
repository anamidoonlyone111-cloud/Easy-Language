# -*- coding: utf-8 -*-
import json, re
from collections import Counter
import tr_google as tg
from wordfreq import zipf_frequency

AR = re.compile(r'[\u0600-\u06FF]')
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
INFL = re.compile(r'^(simple past|past participle|present participle|third[ -]person|plural of|alternative form|alternative spelling|misspelling|obsolete|archaic|eye dialect|synonym of|clipping of|abbreviation of)')
PROPER = re.compile(r'(capital of|city in|town in|village in|given name|surname|male given|female given|state of|county|river in|island of|country in|municipality|province|department of|genus of|letter of the|romanization|abbreviation of a|initialism)', re.I)
def valid_ar(t, kind='word'):
    if not t: return False
    t=t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind=='word' and (len(t)>30 or len(t.split())>4): return False
    if kind=='sentence' and (len(t)<6 or len(t)>220): return False
    return True

g = json.load(open('gcache.json'))
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
opus = json.load(open('opus_examples2.json'))
recs = []
seen = set()
for f in ('kaikki_data.jsonl','kaikki_data2.jsonl','kaikki_data3.jsonl'):
    for line in open(f, encoding='utf-8'):
        r = json.loads(line)
        if r['w'] in seen: continue
        seen.add(r['w']); recs.append(r)
print('records', len(recs), 'opus examples', len(opus))

# 1) معاني ناقصة
need = []
for r in recs:
    w = r['w']
    if w in existing: continue
    ok = any(valid_ar(DIAC.sub('', c).strip(' .،,')) for c in (r['ar'] or []))
    if not ok and not valid_ar((g.get(w) or '').strip(' .،,')): need.append(w)
print('meanings to translate', len(need), flush=True)
if need:
    tg.translate_many(need, 'word', chunk=25, workers=10, progress=False); tg.save(); g.update(tg.cache)

rows = []; st = Counter(); noexample = []
for r in recs:
    w = r['w']
    if w in existing: st['exists'] += 1; continue
    gl = (r['gloss'] or '').lower().strip()
    if INFL.match(gl) and zipf_frequency(w,'en') < 4.6: st['infl'] += 1; continue
    if PROPER.search(gl): st['proper'] += 1; continue
    ar = None
    for c in (r['ar'] or []):
        c2 = DIAC.sub('', c).strip(' .،,')
        if valid_ar(c2): ar = c2; break
    if not ar:
        a = (g.get(w) or '').strip(' .،,')
        if valid_ar(a): ar = a
    if not ar: st['no_meaning'] += 1; continue
    o = opus.get(w)
    if not o: st['no_example'] += 1; noexample.append(w); continue
    if not valid_ar(o['ar'], 'sentence'): st['bad_example'] += 1; continue
    rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                 'gloss': r['gloss'] or '', 'en': o['en'], 'exar': o['ar'], 'cat': None, 'emoji': None})
print(st)
print('rows', len(rows))
json.dump(rows, open('rows_v4.json','w'), ensure_ascii=False)
json.dump(noexample, open('noexample.json','w'))
