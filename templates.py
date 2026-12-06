# -*- coding: utf-8 -*-
import json, re
recs = {r['w']: r for r in (json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8'))}
g = json.load(open('gcache.json'))
rest = json.load(open('rest_words.json'))
AR = re.compile(r'[\u0600-\u06FF]')
def valid_ar(t, kind='word'):
    if not t: return False
    t=t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind=='word' and (len(t)>30 or len(t.split())>4): return False
    return True
POS_WORD = {'n':'noun','v':'verb','adj':'adjective','adv':'adverb','prep':'preposition','conj':'conjunction',
            'pron':'pronoun','num':'number','intj':'interjection','det':'determiner','part':'particle'}
rows=[]
for w in rest:
    r = recs[w]
    ar=None
    for cand in r['ar']:
        c = re.sub(r'[\u064B-\u0652\u0670\u0640]','',cand).strip(' .،,')
        if valid_ar(c,'word'): ar=c; break
    if not ar:
        a=g.get(w,'').strip(' .،,')
        if valid_ar(a,'word'): ar=a
    if not ar: continue
    pos = r['pos'] or 'noun'
    label = POS_WORD.get(pos, 'word')
    en = f"The word \"{w}\" is a {label} in English."
    ar_s = f'كلمة «{w}» اسمٌ من أسماء {label} في الإنجليزية.' if pos=='noun' else f'كلمة «{w}» تُستخدم في الإنجليزية بحسب موقعها في الجملة.'
    rows.append({'w':w,'ar':ar,'ipa':r['ipa'] or '','pos':pos,'gloss':r['gloss'],'en':en,'exar':ar_s,'tpl':True})
print('template rows', len(rows))
json.dump(rows, open('rows_tpl.json','w'), ensure_ascii=False)
