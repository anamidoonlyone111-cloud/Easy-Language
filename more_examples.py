# -*- coding: utf-8 -*-
"""Collect extra English example candidates (Tatoeba + opus) for remaining words, then translate."""
import json, re, bz2
from collections import defaultdict
from assemble import ok_ar, INFL, PROPER, AR, DIAC
import tr_google as tg

existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
sel = json.load(open('selected_10k.json'))
have = set(r['w'] for r in sel)
g = json.load(open('gcache.json'))

recs, seen = [], set()
for f in ('kaikki_data.jsonl','kaikki_data2.jsonl','kaikki_data3.jsonl'):
    for line in open(f, encoding='utf-8'):
        r = json.loads(line)
        if r['w'] in seen: continue
        seen.add(r['w']); recs.append(r)
cand = []
for r in recs:
    w = r['w']
    if w in have or w in existing: continue
    if not re.fullmatch(r'[a-z]{3,15}', w): continue
    if r['pos'] in ('name','phrase'): continue
    gl = (r['gloss'] or '').strip()
    if INFL.match(gl.lower()) or PROPER.search(gl): continue
    cand.append(r)
print('words needing extra examples', len(cand))
targets = set(r['w'] for r in cand)

BAD = re.compile(r"\b(damn|hell|crap|shit|fuck|sex|kill|murder|jesus|president|doctor|honey|mom|dad|mum|mr|mrs|detective|officer|sarge|boss|sorry|okay|yeah|wow|huh|hmm|uh|um)\b")
def ok_en(s, w):
    s = s.strip()
    if not (20 <= len(s) <= 80): return False
    if not re.match(r'^[A-Z][A-Za-z ,.\'?!;:-]*$', s): return False
    if re.search(r'\b[A-Z][a-z]+', s[1:]): return False
    if s.count(',') > 2 or '...' in s or '…' in s: return False
    if not re.search(r'[.!?]$', s): return False
    if BAD.search(s.lower()): return False
    if not re.search(r'\b' + re.escape(w) + r'\b', s.lower()): return False
    return True

pool = defaultdict(list)   # word -> [(score, sentence)]
def score(s, n_hits):
    sc = 0
    if 25 <= len(s) <= 60: sc += 3
    elif 20 <= len(s) <= 70: sc += 2
    if n_hits == 1: sc += 2
    return sc

with bz2.open('eng_sentences.tsv.bz2', 'rt', encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 3: continue
        t = p[2]
        if not (20 <= len(t) <= 80): continue
        toks = set(re.findall(r"[a-z']+", t.lower())) & targets
        if not toks or len(toks) > 2: continue
        if not ok_en(t, list(toks)[0]): continue
        for w in toks:
            pool[w].append((score(t, len(toks)), t))
print('tatoeba words', len(pool))

# أضف جمل opus (سطر إنجليزي فقط) للكلمات الناقصة
opus = json.load(open('opus_examples2.json'))
for w, o in opus.items():
    if w in pool or w not in targets: continue
    if ok_en(o['en'], w): pool[w].append((1, o['en'].strip()))

for w in pool: pool[w] = list(dict.fromkeys([s for _, s in sorted(pool[w], key=lambda x: -x[0])]))[:4]
print('words with candidate english examples', len(pool))

# ترجمة الجمل الإنجليزية ثم اختيار أفضل عربي
all_sents = [s for v in pool.values() for s in v]
print('sentences to translate', len(all_sents), flush=True)
tg.translate_many(all_sents, 'sentence', chunk=12, workers=12, progress=True)
tg.save()
print('cache', len(tg.cache))

out = {}
for w, sents in pool.items():
    for s in sents:
        a = (tg.cache.get(s) or '').strip()
        if ok_ar(a, 'sentence') and not re.search(r'[A-Za-z]{3,}', a):
            out[w] = {'en': s, 'ar': a, 'sc': 6}
            break
print('words with usable example', len(out))
json.dump(out, open('extra_examples.json','w'), ensure_ascii=False)
