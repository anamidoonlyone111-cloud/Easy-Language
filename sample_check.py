import json, random
rows=json.load(open('rows_v4c.json'))
from collections import defaultdict
by=defaultdict(list)
for r in rows: by[r['cat']].append(r)
random.seed(3)
for cat in ['basics','social','daily','media','psychology','travel','trades','body','food','chemistry','math','colors','animals','finance','seasons','fashion','history','science','nature','defense','volunteer','oilgas','accounting','umrah']:
    print('###', cat, len(by[cat]))
    for r in random.sample(by[cat], min(4,len(by[cat]))):
        print('  ', r['w'],'|',r['ar'],'|',r['emoji'],'|',r['en'][:60],'|',r['exar'][:40])
