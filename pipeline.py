# -*- coding: utf-8 -*-
"""Unified pipeline: kaikki records (+Tatoeba examples) -> final dictionary rows."""
import json, re, sys
from collections import Counter
import tr_google as tg

AR = re.compile(r'[\u0600-\u06FF]')
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
INFL = re.compile(r'^(simple past|past participle|present participle|third[ -]person|plural of|alternative form|alternative spelling|misspelling|obsolete|archaic|eye dialect|synonym of|clipping of|abbreviation of)')

def valid_ar(t, kind='word'):
    if not t: return False
    t = t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind == 'word' and (len(t) > 30 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 6 or len(t) > 220): return False
    return True

def load(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')]

def run(paths, out, existing, ex, g, force_translate=True):
    recs = []
    seen = set()
    for p in paths:
        for r in load(p):
            if r['w'] in seen: continue
            seen.add(r['w']); recs.append(r)
    print('records', len(recs))
    # 1) Arabic meanings
    need_m = []
    for r in recs:
        ok = False
        for cand in r['ar']:
            c = DIAC.sub('', cand).strip(' .،,')
            if valid_ar(c, 'word'): ok = True; break
        if not ok and not valid_ar(g.get(r['w'], '').strip(' .،,') if g.get(r['w']) else None, 'word'):
            need_m.append(r['w'])
    if force_translate and need_m:
        print('translating', len(need_m), 'meanings...', flush=True)
        tg.translate_many(need_m, 'word', chunk=25, workers=10, progress=False)
        tg.save(); g.update(tg.cache)
    # 2) candidate examples needing translation
    cand_pairs = {}
    need_s = []
    for r in recs:
        w = r['w']; opts = []
        e = ex.get(w)
        if e:
            en = e['en'].strip()
            if valid_ar((g.get(en) or '').strip(), 'sentence'): opts.append(en)
            elif en not in need_s: need_s.append(en)
            elif True: pass
        if not e:
            for cand in r['examples']:
                cand = re.sub(r'\s+', ' ', cand).strip()
                if not (14 <= len(cand) <= 90): continue
                if re.search(r'[A-Z][a-z]+', cand[1:]): continue
                if any(c in cand for c in '[](){}<>"|'): continue
                if not re.search(r'\b' + re.escape(w) + r'\b', cand.lower()): continue
                if valid_ar((g.get(cand) or '').strip(), 'sentence'): opts.append(cand)
                else: need_s.append(cand)
                break
        if opts: cand_pairs[w] = opts[0]
    need_s = list(dict.fromkeys(need_s))
    if force_translate and need_s:
        print('translating', len(need_s), 'sentences...', flush=True)
        tg.translate_many(need_s, 'sentence', chunk=12, workers=10, progress=False)
        tg.save(); g.update(tg.cache)
    rows = []
    stats = Counter()
    for r in recs:
        w = r['w']
        if w in existing: stats['exists'] += 1; continue
        if INFL.match((r['gloss'] or '').lower().strip()): stats['inflected'] += 1; continue
        ar = None
        for cand in r['ar']:
            c = DIAC.sub('', cand).strip(' .،,')
            if valid_ar(c, 'word'): ar = c; break
        if not ar:
            a = (g.get(w) or '').strip(' .،,')
            if valid_ar(a, 'word'): ar = a
        if not ar: stats['meaning'] += 1; continue
        en_s = None
        e = ex.get(w)
        tries = ([e['en'].strip()] if e else [])
        if not tries:
            for cand in r['examples']:
                cand = re.sub(r'\s+', ' ', cand).strip()
                if 14 <= len(cand) <= 90 and not re.search(r'[A-Z][a-z]+', cand[1:]) \
                   and not any(c in cand for c in '[](){}<>"|') and re.search(r'\b' + re.escape(w) + r'\b', cand.lower()):
                    tries.append(cand); break
        ar_s = None
        for t in tries:
            a = (g.get(t) or '').strip()
            if valid_ar(a, 'sentence'): en_s, ar_s = t, a; break
        if not ar_s: stats['no_example'] += 1; continue
        stats['ok'] += 1
        rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                     'gloss': r['gloss'] or '', 'en': en_s, 'exar': ar_s, 'cat': None, 'emoji': None})
    print(stats)
    json.dump(rows, open(out, 'w'), ensure_ascii=False)
    return rows

if __name__ == '__main__':
    existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
    ex = json.load(open('final_examples.json'))
    g = json.load(open('gcache.json'))
    run(['kaikki_data.jsonl', 'kaikki_data2.jsonl'], 'rows_v2.json', existing, ex, g)
