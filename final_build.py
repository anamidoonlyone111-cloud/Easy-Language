# -*- coding: utf-8 -*-
"""Build final word rows: kaikki meanings + real examples (Tatoeba/kaikki) + translation, plus templates."""
import json, re
from collections import Counter
recs = [json.loads(l) for l in open('kaikki_data.jsonl', encoding='utf-8')]
ex = json.load(open('final_examples.json'))
g = json.load(open('gcache.json'))
rest = set(json.load(open('rest_words.json')))
existing = set(w.strip().lower() for w in json.load(open('/tmp/existing-all.json')))
AR = re.compile(r'[\u0600-\u06FF]')
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')

def valid_ar(t, kind='word'):
    if not t: return False
    t = t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind == 'word' and (len(t) > 30 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 6 or len(t) > 220): return False
    return True

def ar_meaning(r):
    for cand in r['ar']:
        c = DIAC.sub('', cand).strip(' .،,')
        if valid_ar(c, 'word'): return c
    a = (g.get(r['w']) or '').strip(' .،,')
    return a if valid_ar(a, 'word') else None

# ---------- تصنيف ----------
CAT_RULES = [
 ('animals', r'\b(animal|dog|cat|horse|cow|sheep|bird|fish|insect|beast|lion|tiger|bear|wolf|fox|rabbit|mouse|snake|frog|goat|duck|hen|bee|ant|spider|pig|monkey|elephant|whale|shark|eagle|owl|pet)\b'),
 ('body', r'\b(body|hand|foot|head|eye|ear|arm|leg|face|heart|hair|skin|finger|bone|blood|brain|tooth|nose|mouth|knee|shoulder|neck|chest|stomach|wrist|thumb|lip|tongue)\b'),
 ('food', r'\b(food|meal|bread|meat|fruit|vegetable|cook|dish|soup|rice|sugar|salt|flour|cheese|milk|kitchen|eat|taste|hungry|delicious|recipe|coffee|tea|juice|dessert|butter|egg|fish|chicken|beef)\b'),
 ('health', r'\b(health|ill|disease|doctor|medicine|pain|hospital|sick|nurse|surgery|therapy|fever|wound|recover|diet|fitness|exercise|sleep|hygiene)\b'),
 ('family', r'\b(child|baby|family|parent|mother|father|son|daughter|marry|wedding|wife|husband|brother|sister|uncle|aunt|cousin|birth|relative)\b'),
 ('law', r'\b(law|court|judge|legal|crime|justice|contract|right|rule|police|prison|guilt|innocent|trial|evidence|punish|steal|murder|lawyer|legal)\b'),
 ('finance', r'\b(money|price|cost|pay|profit|bank|finance|tax|income|budget|debt|loan|invest|share|market|economy|rich|poor|wealth|salary|wage|expense|fee|cheap|expensive)\b'),
 ('business', r'\b(work|job|business|company|office|employ|manage|project|meeting|client|trade|factory|industry|staff|career|boss|deal|sell|buy|product|service)\b'),
 ('education', r'\b(school|study|learn|teach|student|teacher|education|class|university|exam|lesson|book|degree|knowledge|write|read|library|course|skill)\b'),
 ('transport', r'\b(car|vehicle|truck|bus|train|plane|ship|drive|road|wheel|engine|travel|flight|airport|station|journey|bicycle|traffic|bridge|street)\b'),
 ('technology', r'\b(computer|software|data|internet|digital|machine|electronic|device|code|program|network|screen|phone|robot|system|technology|app|file|online)\b'),
 ('energy', r'\b(oil|gas|fuel|petrol|energy|electric|power|solar|turbine|battery|grid|coal|nuclear|generator)\b'),
 ('environment', r'\b(nature|tree|plant|forest|flower|mountain|earth|green|soil|garden|pollution|climate|water|river|sea|ocean|weather|lake|rain|snow|wind|sky|island|desert|hill|valley|animal|environment)\b'),
 ('military', r'\b(war|army|fight|weapon|soldier|attack|defend|battle|gun|enemy|troop|general|victory|defeat|bomb|soldier|military|peace|sword|shield)\b'),
 ('government', r'\b(government|state|policy|minister|public|citizen|vote|political|president|king|queen|council|official|election|party|senate|congress|parliament|law|country|nation)\b'),
 ('music', r'\b(music|song|sound|sing|dance|instrument|voice|noise|band|concert|melody|guitar|piano|drum|rhythm)\b'),
 ('art', r'\b(art|paint|draw|picture|color|design|beauty|style|museum|artist|statue|photograph|sculpture|poem|poetry|theatre|film)\b'),
 ('sports', r'\b(sport|game|team|ball|run|race|win|lose|score|match|player|coach|champion|football|swim|jump|throw|athlete|olympic)\b'),
 ('psychology', r'\b(think|mind|idea|believe|know|understand|reason|logic|opinion|feel|emotion|fear|hope|sad|happy|angry|mood|memory|worry|confuse|surprise|proud|shame|guilt|desire|want|wish)\b'),
 ('social', r'\b(friend|social|talk|conversation|group|community|people|together|meet|invite|relationship|marriage|neighbour|guest|host|society)\b'),
 ('daily', r'\b(time|hour|minute|day|year|month|week|morning|night|late|early|home|house|room|door|window|clean|sleep|wake|kitchen|chair|table|bed|clothes|shoe|shirt|dress|wear|wash)\b'),
 ('space', r'\b(sky|star|sun|moon|space|planet|light|air|wind|cloud|universe|orbit|rocket|galaxy|comet|astronaut)\b'),
 ('history', r'\b(history|ancient|century|empire|dynasty|heritage|historic|throne|castle|temple|archaeolog|medieval|antique|ancestor)\b'),
 ('cooking', r'\b(cook|boil|fry|bake|slice|chop|pan|pot|oven|recipe|meal|flour|dough|sauce|mix|stir|grill|roast|spice|season|taste|delicious)\b'),
 ('shopping', r'\b(buy|sell|shop|store|market|price|product|discount|order|deliver|cart|brand|cheap|expensive|customer|purchase|sale|money|pay)\b'),
 ('travel', r'\b(travel|trip|journey|hotel|ticket|visa|tourist|visit|holiday|map|guide|passport|luggage|tour|abroad|foreign)\b'),
 ('clothing', r'\b(cloth|wear|dress|shirt|shoe|coat|hat|fabric|tailor|fashion|trouser|jacket|sock|glove|scarf|pocket|button|silk|cotton|wool)\b'),
 ('colors', r'\b(color|red|blue|green|yellow|black|white|shade|bright|dark|brown|pink|purple|orange|grey|golden|silver|pale)\b'),
 ('math', r'\b(number|count|add|sum|equal|measure|angle|circle|square|half|double|figure|calculate|percent|total|average|amount|size|length|width|height|distance)\b'),
 ('physics', r'\b(force|motion|speed|mass|weight|heat|gravity|pressure|wave|friction|electric|energy|power|light|sound|temperature|volume|density)\b'),
 ('chemistry', r'\b(chemical|acid|atom|molecule|gas|liquid|element|compound|reaction|metal|oxygen|hydrogen|carbon|salt|burn|mix)\b'),
 ('biology', r'\b(cell|gene|species|organism|plant|blood|nerve|tissue|evolution|bacteria|virus|brain|muscle|seed|leaf|root|insect)\b'),
 ('electronics', r'\b(device|battery|charger|cable|screen|circuit|electric|phone|camera|speaker|wire|plug|switch|signal|radio|television)\b'),
 ('gaming', r'\b(game|play|level|score|player|character|quest|team|match|win|toy|puzzle|chess|card)\b'),
 ('photography', r'\b(photograph|camera|lens|picture|image|shot|light|focus|frame|film|photo|portrait)\b'),
 ('insurance', r'\b(insure|policy|claim|risk|premium|cover|damage|accident|protect|safe|danger|harm|loss)\b'),
 ('pharmacy', r'\b(medicine|drug|dose|pill|tablet|pharmacy|prescription|pain|vitamin|injection|chemist)\b'),
 ('hospitality', r'\b(hotel|guest|room|serve|service|reception|booking|host|welcome|tourism|restaurant|waiter|menu|tip)\b'),
 ('agriculture', r'\b(farm|field|seed|harvest|crop|soil|plant|grow|irrigation|livestock|wheat|farmer|agriculture|plough|fertilizer)\b'),
 ('coding', r'\b(code|program|function|variable|loop|debug|software|developer|algorithm|data|bug|script|test)\b'),
 ('dataai', r'\b(data|model|predict|train|algorithm|machine|intelligence|statistic|analysis|neural|pattern|learn)\b'),
 ('accounting', r'\b(account|ledger|audit|balance|debit|credit|invoice|tax|budget|financial|report|profit|loss|cost|expense)\b'),
 ('realestate', r'\b(estate|property|rent|house|apartment|buy|sell|land|lease|tenant|price|building|flat|owner)\b'),
 ('cars', r'\b(car|vehicle|engine|tire|brake|drive|road|fuel|speed|wheel|garage|petrol|truck|bicycle|seat|horn)\b'),
 ('hr', r'\b(employ|staff|hire|salary|job|career|recruit|train|manager|interview|vacation|leave|office|worker|team)\b'),
 ('marketing', r'\b(market|advertise|brand|customer|campaign|promote|sale|demand|audience|product|logo|message|media)\b'),
 ('media', r'\b(news|media|report|press|journal|television|radio|broadcast|interview|story|newspaper|magazine|camera|film)\b'),
 ('logistics', r'\b(deliver|ship|transport|cargo|warehouse|supply|package|freight|route|order|load|storage)\b'),
 ('aviation', r'\b(plane|flight|airport|pilot|aircraft|fly|runway|ticket|crew|cabin|wing|jet)\b'),
 ('umrah', r'\b(pilgrim|pray|mosque|holy|hajj|makkah|madinah|fast|charity|worship|religion|god|faith|sacred|heaven)\b'),
 ('volunteer', r'\b(volunteer|charity|help|donate|community|support|kind|poor|need|give|kindness|generous)\b'),
 ('climate', r'\b(climate|temperature|rain|flood|drought|storm|heat|cold|season|thunder|lightning|humidity|fog|ice|freeze)\b'),
 ('digital', r'\b(password|security|hack|virus|network|privacy|protect|online|malware|encrypt|account|access)\b'),
 ('philosophy', r'\b(philosophy|truth|wisdom|exist|real|moral|ethic|meaning|soul|virtue|conscious|spirit|logical|thought|think|philosopher)\b'),
 ('seasons', r'\b(season|summer|winter|spring|autumn|holiday|festival|celebrate|eid|anniversary|gift|party)\b'),
 ('trades', r'\b(craft|tool|hammer|nail|repair|build|worker|carpenter|paint|weld|construct|saw|drill|screw|machine|engineer)\b'),
 ('engineering', r'\b(engineer|design|structure|machine|material|measure|system|technical|stress|build|steel|concrete|foundation|pipe)\b'),
 ('cinema', r'\b(film|movie|actor|scene|screen|story|direct|audience|cinema|drama|theatre|play|stage)\b'),
 ('basics', r'.*'),
]
EMOJI_BY_CAT = {
 'animals':'🐾','body':'🖐️','food':'🍽️','health':'🩺','family':'👨‍👩‍👧','law':'⚖️','finance':'💰','business':'💼',
 'education':'🎓','transport':'🚗','technology':'💻','energy':'⚡','environment':'🌿','military':'⚔️','government':'🏛️',
 'music':'🎵','art':'🎨','sports':'🏆','psychology':'🧠','social':'🤝','daily':'🏠','space':'🌌','history':'📜',
 'cooking':'🍳','shopping':'🛒','travel':'✈️','clothing':'👕','colors':'🎨','math':'📐','physics':'⚛️','chemistry':'🧪',
 'biology':'🧬','electronics':'🔌','gaming':'🎮','photography':'📷','insurance':'🛡️','pharmacy':'💊','hospitality':'🏨',
 'agriculture':'🌾','coding':'⌨️','dataai':'🤖','accounting':'🧮','realestate':'🏠','cars':'🚙','hr':'👥',
 'marketing':'📣','media':'📺','logistics':'🚚','aviation':'✈️','umrah':'🕌','volunteer':'💛','climate':'🌡️',
 'digital':'🔒','philosophy':'🧠','seasons':'🗓️','trades':'🔧','engineering':'📐','cinema':'🎬','basics':'📘'}
EMOJI_OVERRIDE = [
 (r'\b(dog|cat|horse|cow|sheep|goat|bird|fish|lion|tiger|bear|wolf|fox|rabbit|mouse|snake|frog|elephant|monkey|whale|shark|eagle|owl|pig|duck|bee|ant|spider|pet|animal)\b','🐾'),
 (r'\b(bread|meat|fruit|vegetable|soup|rice|sugar|salt|flour|cheese|milk|cake|coffee|tea|juice|pizza|egg)\b','🍽️'),
 (r'\b(water|river|sea|ocean|lake|rain|drink|wave|flood)\b','💧'),
 (r'\b(house|home|room|building|apartment|wall|roof|door|window|floor)\b','🏠'),
 (r'\b(car|vehicle|truck|bus|train|plane|ship|bicycle|road|wheel|engine)\b','🚗'),
 (r'\b(money|price|cost|pay|profit|bank|tax|income|budget|debt|loan|salary|wage)\b','💰'),
 (r'\b(book|read|word|language|letter|story|paper|text|write|dictionary)\b','📖'),
 (r'\b(time|hour|minute|day|year|month|week|morning|night)\b','⏰'),
 (r'\b(music|song|sing|dance|melody|rhythm|guitar|piano|drum)\b','🎵'),
 (r'\b(star|sun|moon|planet|galaxy|space|rocket|comet)\b','🌌'),
 (r'\b(fire|burn|flame|heat|hot)\b','🔥'),
 (r'\b(hand|finger|foot|head|eye|ear|arm|leg|face|heart|hair|skin)\b','🖐️'),
 (r'\b(child|baby|family|mother|father|son|daughter)\b','👨‍👩‍👧'),
 (r'\b(friend|love|kind|happy|smile|laugh)\b','💛'),
 (r'\b(computer|software|code|data|internet|digital|program)\b','💻'),
 (r'\b(tree|plant|forest|flower|leaf|root|seed|garden)\b','🌿'),
 (r'\b(ship|port|cargo|freight|container)\b','🚢'),
]
def pick_category(w, gloss, pos):
    text = f"{w} {gloss or ''}".lower()
    for cid, pat in CAT_RULES:
        if re.search(pat, text): return cid
    return 'basics'
def pick_emoji(w, gloss, pos, cat):
    text = f"{w} {gloss or ''}".lower()
    for pat, em in EMOJI_OVERRIDE:
        if re.search(pat, text): return em
    return {'adj':'✨','adv':'➡️','verb':'🔄','prep':'🔗','pron':'👤','num':'🔢'}.get(pos or '', EMOJI_BY_CAT.get(cat,'📘'))

rows = []
stats = Counter()
for r in recs:
    w = r['w']
    if w in existing: stats['exists'] += 1; continue
    ar = ar_meaning(r)
    if not ar: stats['meaning'] += 1; continue
    # example: tatoeba first, else kaikki example
    en_s = ar_s = None
    e = ex.get(w)
    if e:
        en_s = e['en'].strip()
        ar_s = (g.get(en_s) or '').strip()
        if not valid_ar(ar_s, 'sentence'): ar_s = None
    if not ar_s:
        for cand in r['examples']:
            cand = re.sub(r'\s+', ' ', cand).strip()
            if not (14 <= len(cand) <= 90): continue
            if re.search(r'[A-Z][a-z]+', cand[1:]): continue
            if any(c in cand for c in '[](){}<>"|'): continue
            if not re.search(r'\b' + re.escape(w) + r'\b', cand.lower()): continue
            t = (g.get(cand) or '').strip()
            if valid_ar(t, 'sentence'):
                en_s, ar_s = cand, t; break
    if ar_s:
        cat = pick_category(w, r['gloss'], r['pos'])
        rows.append({'w': w, 'ar': ar, 'ipa': r['ipa'] or '', 'pos': r['pos'] or 'noun',
                     'gloss': r['gloss'] or '', 'en': en_s, 'exar': ar_s, 'cat': cat,
                     'emoji': pick_emoji(w, r['gloss'], r['pos'], cat), 'tpl': False})
        stats['real'] += 1
    else:
        stats['no_example'] += 1
print(stats)
print('category dist:', Counter(r['cat'] for r in rows).most_common(15))
json.dump(rows, open('rows_real.json','w'), ensure_ascii=False)
