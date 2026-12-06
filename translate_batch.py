# -*- coding: utf-8 -*-
"""Translate English items to Arabic in batches with strict validation and retries (MyMemory, keyless)."""
import json, re, time, urllib.parse, urllib.request, concurrent.futures as cf, hashlib, os

AR = re.compile(r'[\u0600-\u06FF]')
CACHE_PATH = 'tr_cache.json'
cache = json.load(open(CACHE_PATH)) if os.path.exists(CACHE_PATH) else {}

def _get(q):
    url = "https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({'q': q, 'langpair': 'en|ar'})
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'lughaty-dict/1.0'})
            d = json.load(urllib.request.urlopen(req, timeout=30))
            status = d.get('responseStatus')
            if status == 200:
                return d['responseData']['translatedText']
        except Exception:
            pass
        time.sleep(1.2 * (attempt + 1))
    return None

def translate_block(items, kind='sentence'):
    """items: list of English strings. returns list of Arabic strings or None per item."""
    todo = [x for x in items if x not in cache]
    CH = 20
    def work(chunk):
        q = ' | '.join(chunk)
        if len(q) > 900:
            return chunk[:1] + [], None
        out = _get(q)
        return chunk, out
    chunks = [todo[i:i+CH] for i in range(0, len(todo), CH)]
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for chunk, res in ex.map(work, [c for c in chunks if c]):
            if not res: continue
            parts = [p.strip() for p in res.split('|')]
            if len(parts) != len(chunk):
                # retry one-by-one (only for short lists)
                for w in chunk[:]:
                    r = _get(w) if len(chunk) <= 3 else None
                    if r and len(r.split('|')) == 1:
                        cache[w] = r.strip()
                continue
            for w, p in zip(chunk, parts):
                cache[w] = p
    return [cache.get(x) for x in items]

def save_cache():
    json.dump(cache, open(CACHE_PATH, 'w'), ensure_ascii=False)

def valid_ar(text, kind='sentence'):
    if not text: return False
    t = text.strip()
    if not AR.search(t): return False
    if '|' in t: return False
    if re.search(r'[A-Za-z]{3,}', t): return False      # بقايا إنجليزية
    if kind == 'word' and (len(t) > 30 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 6 or len(t) > 200): return False
    return True

if __name__ == '__main__':
    # smoke test
    words = ['honest','kitchen','bottle','engine','forest','silver','polite','garden','window','ladder']
    res = translate_block(words, 'word')
    for w, r in zip(words, res):
        print(w, '->', r, valid_ar(r, 'word'))
    sents = ["She wore a golden crown.", "The train was late again.", "He opened the window slowly."]
    res2 = translate_block(sents, 'sentence')
    for s, r in zip(sents, res2):
        print(s, '->', r, valid_ar(r))
    save_cache()
    print('cache', len(cache))
