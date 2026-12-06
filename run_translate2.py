# -*- coding: utf-8 -*-
import json, time
import tr_google as tg
recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
ex = json.load(open('final_examples.json'))
words = [r['w'] for r in recs]
sents = list(dict.fromkeys([ex[w]['en'] for w in words if w in ex]))
print('words', len(words), 'sents', len(sents), flush=True)
t0 = time.time()
tg.translate_many(words, 'word', chunk=25, workers=12)
print(f'words done {time.time()-t0:.0f}s cache={len(tg.cache)}', flush=True); tg.save()
t1 = time.time()
tg.translate_many(sents, 'sentence', chunk=12, workers=12)
print(f'sents done {time.time()-t1:.0f}s cache={len(tg.cache)}', flush=True); tg.save()
okw = sum(1 for w in words if tg.valid_ar(tg.cache.get(w), 'word'))
oks = sum(1 for s in sents if tg.valid_ar(tg.cache.get(s), 'sentence'))
print(f'valid words {okw}/{len(words)} | valid sents {oks}/{len(sents)}')
