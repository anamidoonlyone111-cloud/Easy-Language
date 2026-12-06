# -*- coding: utf-8 -*-
import json, re, unicodedata
from collections import Counter

recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
ex = json.load(open('final_examples.json'))
g = json.load(open('gcache.json'))
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640\u06D6-\u06ED]')
AR = re.compile(r'[\u0600-\u06FF]')

def valid_ar(t, kind='word'):
    if not t: return False
    t = t.strip()
    if not AR.search(t): return False
    if '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind == 'word' and (len(t) > 30 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 6 or len(t) > 220): return False
    return True

POSMAP = {'noun':'n','verb':'v','adj':'adj','adv':'adv','prep':'prep','conj':'conj','pron':'pron',
          'num':'num','interj':'intj','det':'det','particle':'part','postp':'postp','name':'name','name':'name'}

# ---------- تصنيف الكلمات ----------
EMOJI_RULES = [
 (r'\b(dog|cat|horse|cow|sheep|goat|bird|fish|insect|animal|beast|lion|tiger|bear|wolf|fox|rabbit|mouse|snake|frog)\b','🐾'),
 (r'\b(food|meal|bread|meat|fruit|vegetable|cook|dish|soup|rice|sugar|salt|flour|cheese|milk)\b','🍽️'),
 (r'\b(water|river|sea|ocean|lake|rain|drink|liquid|wave|wet)\b','💧'),
 (r'\b(house|home|room|building|apartment|wall|roof|door|window|floor|house)\b','🏠'),
 (r'\b(car|vehicle|truck|bus|train|plane|ship|drive|road|wheel|engine|travel)\b','🚗'),
 (r'\b(money|price|cost|pay|profit|bank|finance|tax|income|budget|debt|loan)\b','💰'),
 (r'\b(law|court|judge|legal|crime|right|rule|justice|contract)\b','⚖️'),
 (r'\b(health|ill|disease|doctor|medicine|pain|hospital|sick|body|blood)\b','🩺'),
 (r'\b(book|read|write|word|language|letter|story|paper|text|speak|say|tell)\b','📖'),
 (r'\b(time|hour|minute|day|year|month|week|morning|night|late|early)\b','⏰'),
 (r'\b(think|mind|idea|believe|know|understand|reason|logic|opinion|feel|emotion)\b','🧠'),
 (r'\b(work|job|business|company|office|employ|manage|project|meeting)\b','💼'),
 (r'\b(school|study|learn|teach|student|teacher|education|class|university)\b','🎓'),
 (r'\b(war|army|fight|weapon|soldier|attack|defend|battle|gun)\b','⚔️'),
 (r'\b(music|song|sound|sing|dance|instrument|voice|noise)\b','🎵'),
 (r'\b(art|paint|draw|picture|color|design|beauty|style)\b','🎨'),
 (r'\b(sport|game|play|team|ball|run|race|win|lose|score)\b','🏆'),
 (r'\b(computer|software|data|internet|digital|machine|electronic|device|code)\b','💻'),
 (r'\b(nature|tree|plant|forest|flower|mountain|earth|green|soil|garden)\b','🌿'),
 (r'\b(sky|star|sun|moon|space|planet|light|air|wind|cloud)\b','🌤️'),
 (r'\b(government|state|policy|minister|public|citizen|vote|political)\b','🏛️'),
 (r'\b(food|kitchen|restaurant|eat|taste|hungry|thirsty|delicious)\b','🍴'),
 (r'\b(hand|foot|head|eye|ear|arm|leg|face|heart|hair|skin|finger)\b','🖐️'),
 (r'\b(child|baby|family|parent|mother|father|son|daughter|marry|wedding)\b','👨‍👩‍👧'),
 (r'\b(friend|love|kind|happy|sad|angry|smile|laugh|cry|feel)\b','💛'),
 (r'\b(question|answer|ask|wonder|doubt|true|false|fact|proof)\b','❓'),
 (r'\b(place|city|town|country|street|map|travel|visit|world)\b','🌍'),
 (r'\b(weapon|danger|risk|safe|protect|threat|emergency)\b','⚠️'),
 (r'\b(build|construct|make|create|produce|tool|machine|repair)\b','🔧'),
 (r'\b(clean|dirty|wash|hygiene|soap|brush)\b','🧼'),
 (r'\b(fire|burn|heat|hot|flame|energy|power)\b','🔥'),
 (r'\b(write|letter|message|mail|sign|document|report)\b','✍️'),
 (r'\b(buy|sell|shop|store|market|trade|price|product)\b','🛒'),
 (r'\b(grow|plant|farm|harvest|seed|field|agriculture)\b','🌾'),
 (r'\b(ship|port|container|cargo|deliver|transport|logistics)\b','🚢'),
 (r'\b(oil|gas|fuel|petrol|energy|electric)\b','🛢️'),
]
CAT_RULES = [
 ('animals', r'\b(animal|dog|cat|horse|cow|sheep|bird|fish|insect|beast|lion|tiger|bear|wolf|fox|rabbit|mouse|snake|frog|goat|duck|hen|bee|ant|spider)\b'),
 ('body',   r'\b(body|hand|foot|head|eye|ear|arm|leg|face|heart|hair|skin|finger|bone|blood|brain|tooth|nose|mouth|knee|shoulder|neck)\b'),
 ('food',   r'\b(food|meal|bread|meat|fruit|vegetable|cook|dish|soup|rice|sugar|salt|flour|cheese|milk|kitchen|eat|taste|hungry|delicious|recipe)\b'),
 ('health', r'\b(health|ill|disease|doctor|medicine|pain|hospital|sick|nurse|surgery|therapy|fever|wound|recover)\b'),
 ('family', r'\b(child|baby|family|parent|mother|father|son|daughter|marry|wedding|wife|husband|brother|sister|uncle|aunt)\b'),
 ('law',    r'\b(law|court|judge|legal|crime|justice|contract|right|rule|police|prison|guilt|innocent|trial|evidence)\b'),
 ('finance',r'\b(money|price|cost|pay|profit|bank|finance|tax|income|budget|debt|loan|invest|share|market|economy|rich|poor)\b'),
 ('business',r'\b(work|job|business|company|office|employ|manage|project|meeting|client|trade|factory|industry|staff|career)\b'),
 ('education',r'\b(school|study|learn|teach|student|teacher|education|class|university|exam|lesson|book|degree|knowledge|write|read)\b'),
 ('transport',r'\b(car|vehicle|truck|bus|train|plane|ship|drive|road|wheel|engine|travel|flight|airport|station|journey)\b'),
 ('technology',r'\b(computer|software|data|internet|digital|machine|electronic|device|code|program|network|screen|phone|robot)\b'),
 ('energy', r'\b(oil|gas|fuel|petrol|energy|electric|power|solar|turbine|battery|grid)\b'),
 ('environment',r'\b(nature|tree|plant|forest|flower|mountain|earth|green|soil|garden|pollution|climate|water|river|sea|ocean|weather)\b'),
 ('military',r'\b(war|army|fight|weapon|soldier|attack|defend|battle|gun|enemy|troop|general|victory|defeat)\b'),
 ('government',r'\b(government|state|policy|minister|public|citizen|vote|political|president|king|queen|council|official)\b'),
 ('music',  r'\b(music|song|sound|sing|dance|instrument|voice|noise|band|concert|melody)\b'),
 ('art',    r'\b(art|paint|draw|picture|color|design|beauty|style|museum|artist|statue|photograph)\b'),
 ('sports', r'\b(sport|game|play|team|ball|run|race|win|lose|score|match|player|coach|champion)\b'),
 ('psychology', r'\b(think|mind|idea|believe|know|understand|reason|logic|opinion|feel|emotion|fear|hope|sad|happy|angry|mood|memory)\b'),
 ('social', r'\b(friend|social|talk|conversation|group|community|people|together|meet|invite|relationship)\b'),
 ('daily',  r'\b(time|hour|minute|day|year|month|week|morning|night|late|early|home|house|room|door|window|clean|sleep|wake)\b'),
 ('space',  r'\b(sky|star|sun|moon|space|planet|light|air|wind|cloud|universe|orbit|rocket)\b'),
 ('history',r'\b(history|ancient|century|past|war|empire|king|tradition|old|origin|ancient)\b'),
 ('cooking',r'\b(cook|boil|fry|bake|slice|chop|pan|pot|oven|recipe|meal|flour|dough|sauce)\b'),
 ('shopping',r'\b(buy|sell|shop|store|market|price|product|discount|order|deliver|cart|brand|cheap|expensive)\b'),
 ('travel', r'\b(travel|trip|journey|hotel|ticket|visa|tourist|visit|holiday|map|guide|passport)\b'),
 ('clothing',r'\b(cloth|wear|dress|shirt|shoe|coat|hat|fabric|tailor|fashion)\b'),
 ('colors', r'\b(color|red|blue|green|yellow|black|white|shade|paint|bright|dark)\b'),
 ('math',   r'\b(number|count|add|sum|equal|measure|angle|circle|square|half|double|figure|calculate)\b'),
 ('physics',r'\b(force|energy|motion|speed|mass|weight|light|heat|sound|electric|gravity|pressure|wave)\b'),
 ('chemistry',r'\b(chemical|acid|atom|molecule|gas|liquid|element|compound|reaction|metal)\b'),
 ('biology',r'\b(cell|gene|species|organism|plant|animal|blood|nerve|tissue|evolution)\b'),
 ('electronics',r'\b(device|battery|charger|cable|screen|circuit|electric|phone|camera|speaker)\b'),
 ('gaming', r'\b(game|play|level|score|player|character|quest|team|match|win)\b'),
 ('photography',r'\b(photograph|camera|lens|picture|image|shot|light|focus|frame|film)\b'),
 ('insurance',r'\b(insure|policy|claim|risk|premium|cover|damage|accident|protect)\b'),
 ('pharmacy',r'\b(medicine|drug|dose|pill|tablet|pharmacy|prescription|pain|vitamin|injection)\b'),
 ('hospitality',r'\b(hotel|guest|room|serve|service|reception|booking|host|welcome|tourism)\b'),
 ('agriculture',r'\b(farm|field|seed|harvest|crop|soil|plant|grow|irrigation|livestock|wheat)\b'),
 ('coding', r'\b(code|program|function|variable|loop|debug|software|developer|algorithm|data)\b'),
 ('dataai', r'\b(data|model|predict|train|algorithm|machine|intelligence|statistic|analysis|neural)\b'),
 ('accounting',r'\b(account|ledger|audit|balance|debit|credit|invoice|tax|budget|financial|report)\b'),
 ('realestate',r'\b(estate|property|rent|house|apartment|buy|sell|land|lease|tenant|price)\b'),
 ('cars',   r'\b(car|vehicle|engine|tire|brake|drive|road|fuel|speed|wheel|garage)\b'),
 ('hr',     r'\b(employ|staff|hire|salary|job|career|recruit|train|manager|interview|vacation)\b'),
 ('marketing',r'\b(market|advertise|brand|customer|campaign|promote|sale|demand|audience|product)\b'),
 ('media',  r'\b(news|media|report|press|journal|television|radio|broadcast|interview|story)\b'),
 ('logistics',r'\b(deliver|ship|transport|cargo|warehouse|supply|package|freight|route|order)\b'),
 ('aviation',r'\b(plane|flight|airport|pilot|aircraft|fly|runway|ticket|crew|cabin)\b'),
 ('umrah',  r'\b(pilgrim|pray|mosque|holy|hajj|makkah|madinah|fast|charity|worship|religion|god)\b'),
 ('volunteer',r'\b(volunteer|charity|help|donate|community|support|kind|poor|need|give)\b'),
 ('climate',r'\b(climate|weather|temperature|rain|flood|drought|storm|heat|cold|season)\b'),
 ('digital',r'\b(password|security|hack|virus|network|data|privacy|protect|online|malware)\b'),
 ('philosophy',r'\b(philosophy|truth|wisdom|exist|real|moral|ethic|meaning|soul|reason|virtue)\b'),
 ('history',r'\b(history|ancient|century|empire|civil|dynasty|tradition|heritage|past)\b'),
 ('seasons',r'\b(season|summer|winter|spring|autumn|holiday|festival|celebrate|eid|year)\b'),
 ('trades', r'\b(craft|tool|hammer|nail|repair|build|worker|carpenter|paint|weld|construct)\b'),
 ('engineering',r'\b(engineer|design|build|structure|machine|material|measure|system|technical|stress)\b'),
 ('cinema', r'\b(film|movie|actor|scene|screen|story|direct|audience|cinema|drama)\b'),
 ('basics', r'.*'),
]
def pick_category(word, gloss, pos):
    text = f"{word} {gloss or ''}".lower()
    for cid, pat in CAT_RULES:
        if re.search(pat, text):
            return cid
    if pos == 'adj': return 'basics'
    if pos == 'verb': return 'basics'
    if pos in ('adv','prep','pron','conj','det','part','intp','num'): return 'basics'
    return 'basics'

def pick_emoji(word, gloss, pos, cat):
    text = f"{word} {gloss or ''}".lower()
    for pat, em in EMOJI_RULES:
        if re.search(pat, text): return em
    return {'adj':'✨','adv':'➡️','verb':'🔄','prep':'🔗','pron':'👤','num':'🔢','conj':'🔗'}.get(pos, '📘')

rows = []
skipped = Counter()
for r in recs:
    w = r['w']
    if w in existing: skipped['exists'] += 1; continue
    # meaning
    ar = None
    for cand in r['ar']:
        c = DIAC.sub('', cand).strip(' .،,')
        if valid_ar(c, 'word'): ar = c; break
    if not ar:
        a2 = g.get(w)
        if a2:
            a2 = a2.strip(' .،,')
            if valid_ar(a2, 'word'): ar = a2
    if not ar: skipped['meaning'] += 1; continue
    # example
    e = ex.get(w)
    if not e: skipped['example'] += 1; continue
    en_s = e['en'].strip()
    ar_s = (g.get(en_s) or '').strip()
    if not valid_ar(ar_s, 'sentence'): skipped['sentence_ar'] += 1; continue
    # ipa
    ipa = r['ipa'] or ''
    rows.append({'w': w, 'ar': ar, 'ipa': ipa, 'pos': r['pos'], 'gloss': r['gloss'],
                 'en': en_s, 'exar': ar_s, 'cat': pick_category(w, r['gloss'], r['pos']),
                 'emoji': pick_emoji(w, r['gloss'], r['pos'], None)})
print('rows', len(rows), 'skipped', dict(skipped))
print('category distribution:', Counter(r['cat'] for r in rows).most_common(12))
print('pos distribution:', Counter(r['pos'] for r in rows).most_common())
json.dump(rows, open('rows.json','w'), ensure_ascii=False)
