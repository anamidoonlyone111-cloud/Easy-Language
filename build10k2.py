# -*- coding: utf-8 -*-
import json, re
from collections import Counter, defaultdict
from wordfreq import zipf_frequency
from assemble import classify, emoji_for, ok_ar, INFL, PROPER, AR, DIAC, is_proper
import tr_google as tg

TARGET_N = 10000
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
g = json.load(open('gcache.json'))
opus = json.load(open('opus_examples2.json'))
extra = json.load(open('extra_examples.json'))

BAD = re.compile(r"\b(damn|hell|crap|shit|fuck|sex|kill|murder|jesus|president|doctor|honey|mom|dad|mum|mr|mrs|detective|officer|sarge|boss|sorry|okay|yeah|wow|huh|hmm|uh|um)\b")
def ex_ok(en, ar, w):
    if not (20 <= len(en) <= 80) or not (10 <= len(ar) <= 150): return False
    if re.search(r'(?<![.!?]\s)\b[A-Z][a-z]{2,}', en[1:]): return False   # أسماء علم داخل الجملة
    if re.search(r'[A-Z]{2,}', en): return False                           # اختصارات لاتينية كبيرة
    if not AR.search(ar) or re.search(r'[A-Za-z]{3,}', ar): return False
    if '...' in en or '…' in en or '"' in en: return False
    if BAD.search(en.lower()): return False
    if not re.search(r'\b' + re.escape(w) + r'\b', en.lower()): return False
    return True

recs, seen = [], set()
for f in ('kaikki_data.jsonl','kaikki_data2.jsonl','kaikki_data3.jsonl'):
    for line in open(f, encoding='utf-8'):
        r = json.loads(line)
        if r['w'] in seen: continue
        seen.add(r['w']); recs.append(r)
print('records', len(recs))

cand = []
for r in recs:
    w = r['w']
    if w in existing or not re.fullmatch(r'[a-z]{3,15}', w): continue
    if r['pos'] in ('name','phrase'): continue
    gl = (r['gloss'] or '').strip()
    if INFL.match(gl.lower()) or PROPER.search(gl): continue
    if is_proper(w): continue
    o = opus.get(w); e = extra.get(w)
    ok_o = o and ex_ok(o['en'], o['ar'], w)
    ok_e = e and ex_ok(e['en'], e['ar'], w)
    if not ok_o and not ok_e: continue
    cand.append((r, e if ok_e else o))
print('candidates', len(cand))

need = []
for r, e in cand:
    ok = any(ok_ar(DIAC.sub('', c).strip(' .،,')) for c in (r['ar'] or []))
    if not ok and not ok_ar((g.get(r['w']) or '').strip(' .،,')): need.append(r['w'])
print('meaning translations needed', len(need), flush=True)
if need:
    tg.translate_many(need, 'word', chunk=25, workers=12, progress=False); tg.save(); g.update(tg.cache)

rows = []
for r, e in cand:
    w = r['w']
    ar = None
    for c in (r['ar'] or []):
        c2 = DIAC.sub('', c).strip(' .،,')
        if ok_ar(c2): ar = c2; break
    if not ar:
        a = (g.get(w) or '').strip(' .،,')
        if ok_ar(a): ar = a
    if not ar: continue
    cat = classify(w, r['gloss'], r['pos'])
    rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                 'gloss': r['gloss'] or '', 'en': e['en'].strip(), 'exar': e['ar'].strip(),
                 'cat': cat, 'emoji': emoji_for(w, r['gloss'], cat), 'zipf': zipf_frequency(w,'en')})
print('rows', len(rows))
bycat = defaultdict(list)
for r in rows: bycat[r['cat']].append(r)
for k in bycat: bycat[k].sort(key=lambda x: -x['zipf'])
supply = {k: len(v) for k, v in bycat.items()}
wtsum = sum(v ** 0.7 for v in supply.values())
quota = {k: max(42, min(len(bycat[k]), int(TARGET_N * (v ** 0.7) / wtsum))) for k, v in supply.items()}
sel = []
for k, v in bycat.items(): sel.extend(v[:quota[k]])
print('selected', len(sel), 'of', TARGET_N)
if len(sel) < TARGET_N:
    chosen = set(r['w'] for r in sel)
    rest = sorted([r for r in rows if r['w'] not in chosen], key=lambda x: -x['zipf'])
    sel.extend(rest[:TARGET_N - len(sel)])
if len(sel) > TARGET_N:
    sel = sorted(sel, key=lambda r: -r['zipf'])[:TARGET_N]
rest_reserve = sorted([r for r in rows if r['w'] not in set(x['w'] for x in sel)], key=lambda x: -x['zipf'])
json.dump([{k:v for k,v in r.items() if k!='gloss'} for r in rest_reserve], open('reserve.json','w'), ensure_ascii=False)
sel.sort(key=lambda r: (r['cat'], -r['zipf']))
print('final', len(sel), 'categories', len(set(r['cat'] for r in sel)))
print(Counter(r['cat'] for r in sel).most_common())
json.dump(sel, open('selected_10k.json','w'), ensure_ascii=False)
