# -*- coding: utf-8 -*-
"""Observe which candidate words appear in example sentences that have Arabic (or Chinese fallback) translations."""
import bz2, json, re
cands = [w for w, z in json.load(open('cands.json'))]
cset = set(cands)

def load_sent(path):
    d = {}
    with bz2.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 3: d[p[0]] = p[2]
    return d

def load_links(path):
    d = {}
    with bz2.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) == 2: d.setdefault(p[0], []).append(p[1])
    return d

ara = load_sent('ara_sentences.tsv.bz2'); zh = load_sent('zh_sentences.tsv.bz2')
l_ar = load_links('eng-ara_links.tsv.bz2'); l_zh = load_links('eng-zho_links.tsv.bz2')
print('loaded', len(ara), len(zh), len(l_ar), len(l_zh))

hits = {}
with bz2.open('eng_sentences.tsv.bz2', 'rt', encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 3: continue
        eid, txt = p[0], p[2]
        low = txt.lower()
        toks = set(re.findall(r"[a-z]+", low))
        inter = cset & toks
        if not inter: continue
        tgt = None; lang = None
        for aid in l_ar.get(eid, ())[:2]:
            a = ara.get(aid)
            if a and 6 <= len(a) <= 110: tgt, lang = a, 'ar'; break
        if not tgt:
            for zid in l_zh.get(eid, ())[:2]:
                z = zh.get(zid)
                if z and 2 <= len(z) <= 40: tgt, lang = z, 'zh'; break
        if not tgt: continue
        for w in inter: hits[w] = 1
print('candidates located with example:', len(hits))
json.dump(sorted(hits), open('located.json','w'))
top = cands[:15000]
print('located within top15000:', sum(1 for w in top if w in hits), 'of', len(top))
print('located 15000-25000:', sum(1 for w in cands[15000:25000] if w in hits))
