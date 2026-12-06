# -*- coding: utf-8 -*-
import json, re
recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
print('kaikki records', len(recs))
ex = json.load(open('final_examples.json'))
cands = [w for w,z in json.load(open('cands.json'))]
rank = {w:i for i,w in enumerate(cands)}
AR = re.compile(r'[\u0600-\u06FF]')
def clean_ar(a):
    a = re.sub(r'\s+',' ', a).strip(' .،,')
    if not a or not AR.search(a): return None
    if len(a) > 28: return None                    # ترجمة طويلة = شرح مش كلمة
    if re.search(r'[A-Za-z]{2,}', a): return None  # لاتيني
    return a
stat = {'no_ar':0,'ok':0,'no_example':0,'no_ipa':0}
kept = []
pos_map = {'noun':'noun','verb':'verb','adj':'adj','adv':'adv','prep':'prep','conj':'conj','pron':'pron','num':'num','interj':'interj','det':'det'}
for r in recs:
    w = r['w']
    ar = None
    for a in r['ar']:
        c = clean_ar(a)
        if c: ar = c; break
    if not ar:
        stat['no_ar'] += 1; continue
    e = ex.get(w)
    if not e: stat['no_example'] += 1; continue
    ipa = r['ipa']
    if not ipa: stat['no_ipa'] += 1
    kept.append({'w':w,'ar':ar,'ipa':ipa,'pos':pos_map.get(r['pos'], r['pos'] or ''),'en':e['en'],'exar':e['ar'],'exlang':e['lang'],'rank':rank.get(w,99999)})
stat['ok'] = len(kept)
print(stat)
print('pos dist:', {p: sum(1 for k in kept if k['pos']==p) for p,_ in sorted(((p,0) for p in set(k['pos'] for k in kept)))})
json.dump(kept, open('kept.json','w'), ensure_ascii=False)
for k in kept[:12]: print(k)
