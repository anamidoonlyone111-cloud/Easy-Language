# -*- coding: utf-8 -*-
"""Translate all target words + example sentences; report coverage."""
import json, time, sys
import translate_batch as tb

recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
ex = json.load(open('final_examples.json'))

words = [r['w'] for r in recs]
word_parts = []
for r in recs:
    if r['ar']:
        for a in r['ar'][:2]: word_parts.append(a)
word_parts = list(dict.fromkeys(word_parts))
sents = [ex[w]['en'] for w in words if w in ex]
sents = list(dict.fromkeys(sents))
print('words', len(words), 'word arabic variants', len(word_parts), 'sentences', len(sents), flush=True)

t0 = time.time()
r1 = tb.translate_block(word_parts, 'word')
print(f'words translated in {time.time()-t0:.0f}s; cache={len(tb.cache)}', flush=True)
tb.save_cache()
t1 = time.time()
r2 = tb.translate_block(sents, 'sentence')
print(f'sentences translated in {time.time()-t1:.0f}s; cache={len(tb.cache)}', flush=True)
tb.save_cache()

okw = sum(1 for x in r1 if tb.valid_ar(x, 'word'))
oks = sum(1 for x in r2 if tb.valid_ar(x))
print(f'valid word translations {okw}/{len(word_parts)}  | valid sentences {oks}/{len(sents)}')
