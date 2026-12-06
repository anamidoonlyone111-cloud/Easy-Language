# -*- coding: utf-8 -*-
"""Fetch kaikki.org entries for the selected target words and extract Arabic translations, POS, IPA."""
import json, time, urllib.request, concurrent.futures as cf, re, os, sys

cands = [w for w, z in json.load(open('cands.json'))]
located = set(json.load(open('located.json')))
TARGET_N = 11400
targets = [w for w in cands if w in located][:TARGET_N]
json.dump(targets, open('targets.json','w'))
print('targets', len(targets), flush=True)

BASE = "https://kaikki.org/dictionary/English/meaning/{a}/{ab}/{w}.jsonl"
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')

def fetch(w):
    url = BASE.format(a=w[0], ab=w[:2], w=w)
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'lughaty-dict/1.0'})
            return w, urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
        except Exception:
            time.sleep(0.6)
    return w, None

out = open('kaikki_data.jsonl','w', encoding='utf-8')
t0 = time.time(); done = 0; hits = 0
with cf.ThreadPoolExecutor(max_workers=24) as ex:
    for w, data in ex.map(fetch, targets):
        done += 1
        rec = {'w': w, 'ar': [], 'pos': None, 'ipa': None, 'gloss': None, 'examples': []}
        if data:
            hits += 1
            for line in data.strip().split('\n'):
                try: r = json.loads(line)
                except: continue
                if r.get('lang_code') not in (None, 'en'): continue
                if rec['pos'] is None and r.get('pos'): rec['pos'] = r['pos']
                if rec['ipa'] is None:
                    for s in r.get('sounds') or []:
                        if s.get('ipa'): rec['ipa'] = s['ipa']; break
                for t in (r.get('translations') or []):
                    if t.get('code') == 'ar':
                        word = DIAC.sub('', (t.get('word') or '')).strip()
                        if word and word not in rec['ar']: rec['ar'].append(word)
                for s in (r.get('senses') or [])[:4]:
                    if rec['gloss'] is None and s.get('glosses'): rec['gloss'] = s['glosses'][0]
                    for e in (s.get('examples') or [])[:2]:
                        t = (e.get('text') or '').strip()
                        if 10 <= len(t) <= 90 and '[' not in t and '(' not in t and t not in rec['examples']:
                            rec['examples'].append(t)
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        if done % 500 == 0:
            out.flush()
            el = time.time() - t0
            print(f'[{el/60:.1f}m] {done}/{len(targets)} ({hits} found) eta {el/done*(len(targets)-done)/60:.1f}m', flush=True)
out.close()
print('DONE', hits, 'of', len(targets), 'in', round((time.time()-t0)/60,1), 'min', flush=True)
