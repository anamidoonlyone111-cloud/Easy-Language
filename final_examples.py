# -*- coding: utf-8 -*-
import bz2, json, re
cands = [w for w,z in json.load(open('cands.json'))]
targets = set(json.load(open('targets.json')))
rank = {w:i for i,w in enumerate(cands)}

def load_sent(path):
    d={}
    with bz2.open(path,'rt',encoding='utf-8') as f:
        for line in f:
            p=line.rstrip('\n').split('\t')
            if len(p)>=3: d[p[0]]=p[2]
    return d
def load_links(path):
    d={}
    with bz2.open(path,'rt',encoding='utf-8') as f:
        for line in f:
            p=line.rstrip('\n').split('\t')
            if len(p)==2: d.setdefault(p[0],[]).append(p[1])
    return d
ara = load_sent('ara_sentences.tsv.bz2'); zh = load_sent('zh_sentences.tsv.bz2')
l_ar = load_links('eng-ara_links.tsv.bz2'); l_zh = load_links('eng-zho_links.tsv.bz2')

best = {}
def clean_en(s):
    s = re.sub(r'\s+',' ', s).strip()
    return s
with bz2.open('eng_sentences.tsv.bz2','rt',encoding='utf-8') as f:
    for line in f:
        p=line.rstrip('\n').split('\t')
        if len(p)<3: continue
        eid, txt = p[0], p[2]
        if not (14 <= len(txt) <= 80): continue
        if re.search(r'[A-Z][a-z]+', txt[1:]): continue      # أسماء علم
        if any(c in txt for c in '[](){}<>"|'): continue
        toks = set(re.findall(r"[a-z]+", txt.lower()))
        inter = toks & targets
        if not inter: continue
        tgt=None; lang=None
        for aid in l_ar.get(eid, ())[:2]:
            a = ara.get(aid)
            if a and 8 <= len(a) <= 100: tgt,lang = a,'ar'; break
        if not tgt:
            for zid in l_zh.get(eid, ())[:2]:
                z = zh.get(zid)
                if z and 2 <= len(z) <= 40: tgt,lang = z,'zh'; break
        if not tgt: continue
        score = 0
        if 25 <= len(txt) <= 60: score += 3
        if lang=='ar': score += 2
        if len(inter) == 1: score += 2
        elif len(inter) > 2: score -= 3
        if txt[0].isupper(): score += 1
        en = clean_en(txt); tgt = re.sub(r'\s+',' ',tgt).strip()
        for w in inter:
            cur = best.get(w)
            if cur is None or score > cur[0]:
                best[w] = (score, en, tgt, lang)
print('examples:', len(best), 'of targets', len(targets))
json.dump({w:{'en':v[1],'ar':v[2],'lang':v[3]} for w,v in best.items()}, open('final_examples.json','w'), ensure_ascii=False)
zh_n = sum(1 for v in best.values() if v[3]=='zh')
print('arabic examples:', len(best)-zh_n, '| chinese fallback:', zh_n)
