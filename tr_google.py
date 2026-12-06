# -*- coding: utf-8 -*-
"""Fast, validated English→Arabic translation via clients5 (dict-chrome-ex endpoint)."""
import json, os, re, time, urllib.parse, urllib.request, concurrent.futures as cf

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
AR = re.compile(r'[\u0600-\u06FF]')
CACHE = 'gcache.json'
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def _raw(q):
    url = "https://clients5.google.com/translate_a/t?" + urllib.parse.urlencode(
        {'client': 'dict-chrome-ex', 'sl': 'en', 'tl': 'ar', 'q': q})
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode('utf-8')
            j = json.loads(data)
            if isinstance(j, list) and j: return str(j[0])
        except Exception:
            time.sleep(0.8 * (attempt + 1))
    return None

def translate_many(items, kind='word', chunk=25, workers=10, progress=True):
    todo = [x for x in items if x not in cache]
    chunks = [todo[i:i+chunk] for i in range(0, len(todo), chunk)]
    t0 = time.time(); done = 0
    def work(ch):
        out = _raw(' | '.join(ch))
        return ch, out
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for ch, out in ex.map(work, chunks):
            done += 1
            if out:
                parts = [p.strip() for p in out.split('|')]
                if len(parts) == len(ch):
                    for w, p in zip(ch, parts): cache[w] = p
                elif len(parts) == 1 and len(ch) == 1:
                    cache[ch[0]] = parts[0]
            if progress and done % 40 == 0:
                print(f'  {done}/{len(chunks)} chunks, cache={len(cache)}, {time.time()-t0:.0f}s', flush=True)
    return [cache.get(x) for x in items]

def save(): json.dump(cache, open(CACHE, 'w'), ensure_ascii=False)

def valid_ar(text, kind='word'):
    if not text: return False
    t = text.strip()
    if not AR.search(t): return False
    if '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind == 'word' and (len(t) > 30 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 6 or len(t) > 220): return False
    return True

if __name__ == '__main__':
    words = ['honest','kitchen','bottle','engine','forest','polite','ladder','window','valley','courage','burden','fragile']
    r = translate_many(words)
    for w, a in zip(words, r): print(w, '->', a, valid_ar(a))
    s = ["She wore a golden crown.", "The train was late again.", "He opened the window slowly."]
    r2 = translate_many(s, 'sentence', chunk=5)
    for x, a in zip(s, r2): print(x, '->', a, valid_ar(a, 'sentence'))
    save(); print('cache', len(cache))
