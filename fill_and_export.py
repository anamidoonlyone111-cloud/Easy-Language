# -*- coding: utf-8 -*-
"""Fill to exactly 10,000 real words, then export selected_10k.json"""
import json, re
from collections import Counter
from assemble import is_proper

sel = json.load(open('selected_10k.json'))
res = json.load(open('reserve.json'))
BLOCK = re.compile(r'\b(penis|vagina|sex|porn|nude|naked|rape|murder|suicide|drunk|drug|damn|hell|fuck|shit|crap|bastard|whore|slut|bitch|condom|prostitut)\b')
def ok(r):
    if is_proper(r['w']): return False
    if BLOCK.search(r['en'].lower()): return False
    if len(r['w']) < 3: return False
    return True
have = set(r['w'] for r in sel)
add = [r for r in res if r['w'] not in have and ok(r)]
print('reserve usable', len(add))
need = 10000 - len(sel)
extra = add[:need]
sel.extend(extra)
print('added', len(extra), '-> total', len(sel))
json.dump(sel, open('selected_10k.json','w'), ensure_ascii=False)
print(Counter(r['cat'] for r in sel).most_common(5))
