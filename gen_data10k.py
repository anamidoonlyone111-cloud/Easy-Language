# -*- coding: utf-8 -*-
"""Write /home/user/data-10k.js from selected_10k.json"""
import json, re
from collections import OrderedDict, Counter

sel = json.load(open('selected_10k.json'))
existing_en = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))

def clean(s):
    s = (s or '').replace('|', '/').replace('\\', '')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

by = OrderedDict()
seen = set()
for r in sel:
    en = clean(r['w']).capitalize() if len(r['w']) > 2 else clean(r['w'])
    key = en.lower()
    if key in existing_en or key in seen: continue
    seen.add(key)
    ar = clean(r['ar'])
    ipa = clean(r['ipa']) or ''
    if ipa and not (ipa.startswith('/') and ipa.endswith('/')): ipa = '/' + ipa.strip('/') + '/'
    em = r['emoji'] or '📘'
    ex = clean(r['en'])
    if ex and ex[0].islower(): ex = ex[0].upper() + ex[1:]
    exar = clean(r['exar'])
    line = '|'.join([en, ar, ipa, em, ex, exar])
    by.setdefault(r['cat'], []).append(line)
cat_counts = {k: len(v) for k, v in by.items()}
total = sum(cat_counts.values())
print('total lines', total, 'categories', len(by))

out = []
out.append("/* ============================================================\n   لُغتي — توسعة كبرى: ١٠ آلاف كلمة جديدة في كل المجالات\n   ============================================================ */\n")
out.append("const words10kByCategory = {")
for cat, lines in by.items():
    block = '\n'.join(lines)
    block = block.replace('`', "'").replace('${', '$ {')
    out.append(f'{cat}: `{block}`,')
out.append("};")
js = '\n'.join(out)
open('/home/user/data-10k.js','w',encoding='utf-8').write(js)
print('bytes', len(js.encode()))
json.dump(cat_counts, open('cat_counts.json','w'))
