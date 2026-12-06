# -*- coding: utf-8 -*-
import json, re
from collections import Counter
import tr_google as tg

AR = re.compile(r'[\u0600-\u06FF]')
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
INFL = re.compile(r'^(simple past|past participle|present participle|third[ -]person|plural of|alternative form|alternative spelling|misspelling|obsolete|archaic|eye dialect|synonym of|clipping of|abbreviation of)')
def valid_ar(t, kind='word'):
    if not t: return False
    t=t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind=='word' and (len(t)>30 or len(t.split())>4): return False
    if kind=='sentence' and (len(t)<6 or len(t)>220): return False
    return True

g = json.load(open('gcache.json'))
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')] + [json.loads(l) for l in open('kaikki_data2.jsonl', encoding='utf-8')]
rows_v2 = json.load(open('rows_v2.json'))
opus = json.load(open('opus_examples.json'))
have = set(r['w'] for r in rows_v2)
todo = [r for r in recs if r['w'] not in have and r['w'] in opus and r['w'] not in existing]
print('opus candidates', len(todo))

# معاني ناقصة -> ترجمة
need = []
for r in todo:
    if INFL.match((r['gloss'] or '').lower().strip()): continue
    ok = any(valid_ar(DIAC.sub('',c).strip(' .،,')) for c in r['ar']) if r['ar'] else False
    if not ok and not valid_ar((g.get(r['w']) or '').strip(' .،,')): need.append(r['w'])
print('meanings to translate', len(need))
if need:
    tg.translate_many(need, 'word', chunk=25, workers=10, progress=False); tg.save(); g.update(tg.cache)

new_rows = []
st = Counter()
for r in todo:
    w = r['w']
    if INFL.match((r['gloss'] or '').lower().strip()): st['infl'] += 1; continue
    ar = None
    for c in r['ar']:
        c2 = DIAC.sub('', c).strip(' .،,')
        if valid_ar(c2): ar = c2; break
    if not ar:
        a = (g.get(w) or '').strip(' .،,')
        if valid_ar(a): ar = a
    if not ar: st['no_meaning'] += 1; continue
    o = opus[w]
    if not valid_ar(o['ar'], 'sentence'): st['bad_ar'] += 1; continue
    new_rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                     'gloss': r['gloss'] or '', 'en': o['en'], 'exar': o['ar'], 'cat': None, 'emoji': None,
                     'src': 'opus'})
    st['ok'] += 1
print(st)
for r in rows_v2: r['src'] = 'tatoeba'
allrows = rows_v2 + new_rows
print('TOTAL rows', len(allrows))
json.dump(allrows, open('rows_v3.json','w'), ensure_ascii=False)
for r in allrows[:5] + new_rows[:5]: print(r['w'], '|', r['ar'], '|', r['en'], '|', r['exar'])
