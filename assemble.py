# -*- coding: utf-8 -*-
"""Assemble the 10,000 new dictionary rows with strict quality filters."""
import json, re
from collections import Counter, defaultdict
from wordfreq import zipf_frequency
from nltk.corpus import wordnet as wn
import tr_google as tg

AR = re.compile(r'[\u0600-\u06FF]')
DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
INFL = re.compile(r'^(simple past|past participle|present participle|third[ -]person|plural of|alternative form|alternative spelling|misspelling|obsolete|archaic|eye dialect|synonym of|clipping of|abbreviation of|initialism of)')
PROPER = re.compile(r'(capital of|largest city|city in|town in|village in|given name|surname|male given|female given|state of|county|river in|island of|country in|municipality|province|department of|genus of|letter of the|romanization|district of|borough|neighbou?rhood in|region of|commune|parish|tribe|dynasty of|abbreviation|initialism|acronym|chemical symbol|SI unit|currency symbol)', re.I)

def ok_ar(t, kind='word'):
    if not t: return False
    t = t.strip()
    if not AR.search(t) or '|' in t or re.search(r'[A-Za-z]{2,}', t): return False
    if kind == 'word' and (len(t) > 28 or len(t.split()) > 4): return False
    if kind == 'sentence' and (len(t) < 8 or len(t) > 190): return False
    return True

# ---------- تصنيف بالكلمة نفسها أولاً ----------
HEAD_RULES = [
 ('umrah', r'^(pilgrim|pilgrimage|hajj|umrah|mosque|prayer|worship|sacred|holy|faith|religion|religious|god|goddess|heaven|paradise|ritual|fasting|charity|quran|prophet|angel|saint|blessing|sin|mercy)$'),
 ('pharmacy', r'(medic|drug|pill|tablet|pharmac|prescription|vitamin|injection|antibiotic|ointment|syrup|vaccine|remedy|dose|dosage|painkiller|sedative|analgesic)'),
 ('insurance', r'(insur|premium|indemn|coverage|underwrit|deductible|actuar|reimburse|policyholder)'),
 ('aviation', r'(aircraft|airplane|aeroplane|airport|pilot|flight|aviation|runway|jet|cockpit|airline|helicopter|hangar|turbulence|airfield)'),
 ('logistics', r'(cargo|freight|warehous|shipment|logistic|consignment|pallet|inventory|dispatch|courier|consign)'),
 ('marketing', r'(marketing|advertis|brand|campaign|promotion|slogan|publicity|sponsor|customer|consumer|retailer|merchandis)'),
 ('hr', r'(employee|employer|recruit|hiring|salary|wage|career|vacancy|resume|payroll|personnel|appraisal|onboarding|resignation|overtime|workforce|internship)'),
 ('accounting', r'(accounting|accountant|ledger|audit|debit|credit|invoice|bookkeep|depreciation|revenue|fiscal|voucher|reconcil|expenditure|payable|receivable)'),
 ('realestate', r'(property|estate|rent|lease|tenant|landlord|mortgage|apartment|premises|deed|condominium|housing|landlord|freehold)'),
 ('cars', r'(automobile|car|vehicle|engine|tire|tyre|brake|gearbox|clutch|steering|bonnet|dashboard|sedan|van|tailgate|chassis|radiator|exhaust|bumper|spare wheel)'),
 ('dataai', r'(algorithm|neural|dataset|classifier|regression|predictive|inference|automation|analytics|machine|statistic|modelling|heuristic|clustering)'),
 ('coding', r'(code|coding|program|programmer|compiler|software|debug|syntax|script|database|repository|runtime|semicolon|function call)'),
 ('digital', r'(password|encrypt|cyber|hacking|malware|firewall|privacy|phishing|authentication|breach|spyware|login|username|ransomware|backup|cloud)'),
 ('electronics', r'(circuit|voltage|resistor|capacitor|transistor|semiconductor|microchip|solder|diode|motherboard|antenna|oscilloscope|amplifier|insulator|relay|fuse|socket|charger|battery)'),
 ('gaming', r'(gaming|gamer|gameplay|arcade|console|joystick|quest|dice|puzzle|chess|checkers|tournament|scoreboard)'),
 ('photography', r'(photograph|photographer|camera|lens|aperture|shutter|exposure|tripod|portrait|selfie|pixel|resolution|zoom|flashbulb)'),
 ('cinema', r'(cinema|movie|film|actor|actress|director|screenplay|scene|script|documentary|trailer|premiere|subtitle|dubbing|montage|sequel|studio|cast)'),
 ('media', r'(news|journal|newspaper|magazine|broadcast|press|reporter|headline|editor|television|radio|channel|media|columnist|paparazzi|bulletin)'),
 ('hospitality', r'(hotel|guest|reception|concierge|booking|reservation|tourism|tourist|waiter|waitress|menu|suite|lobby|resort|inn|hostel|cuisine)'),
 ('travel', r'(travel|trip|journey|visa|passport|luggage|baggage|itinerary|souvenir|holiday|vacation|sightseeing|guidebook|destination|backpack|excursion|cruise)'),
 ('transport', r'(transport|traffic|highway|motorway|station|platform|railway|railroad|subway|metro|commut|pedestrian|junction|tram|trolley|intersection|roundabout)'),
 ('agriculture', r'(farm|farmer|crop|harvest|irrigat|fertiliz|pesticide|livestock|plough|plow|tractor|wheat|barley|orchard|greenhouse|agricultur|granary|sowing|manure|threshing|pasture)'),
 ('environment', r'(pollution|recycle|recycl|conservation|sustainab|emission|ecolog|biodiversity|deforestation|contamination|sewage|landfill|ozone|extinct|endangered|protected area|conservationist)'),
 ('climate', r'(climate|drought|flood|hurricane|cyclone|storm|temperature|humidity|monsoon|glacier|emission|heatwave|blizzard|thunder|lightning|frost|fog|snow|rain|wind)'),
 ('energy', r'(petroleum|refinery|diesel|gasoline|petrol|solar|turbine|nuclear|generator|electricity|renewable|coal|pipeline|hydropower|geothermal|voltage)'),
 ('oilgas', r'(crude|drilling|derrick|barrel|kerosene|lubricant|petrochemical|offshore|oilfield|reservoir)'),
 ('physics', r'(physics|velocity|acceleration|momentum|gravity|friction|mass|wavelength|frequency|thermodynam|quantum|relativity|pressure|density|magnetic|optic|inertia|friction|pulley|lever|torque)'),
 ('chemistry', r'(chemistry|molecule|atom|acid|alkali|compound|solution|isotope|oxidation|catalyst|solvent|sulfur|oxygen|hydrogen|carbon|nitrogen|sodium|potassium|calcium|iron|copper|zinc|mercury|chlorine|helium|neon|polyester|polymer|polystyrene|protein)'),
 ('biology', r'(biology|cell|gene|dna|protein|enzyme|organism|bacteria|virus|evolution|species|chromosome|metabolism|tissue|hormone|microbe|cell|nerve|muscle|photosynthesis|ecosystem|insulin)'),
 ('math', r'(arithmetic|algebra|geometry|equation|fraction|decimal|percent|multiply|subtract|addition|triangle|polygon|radius|diameter|calculus|statistic|average|ratio|integer|integer|theorem|angle|perimeter|circumference|probability|logarithm|matrix|algebraic)'),
 ('space', r'(astronaut|planet|galaxy|comet|asteroid|orbit|telescope|satellite|nebula|cosmic|universe|rocket|lunar|meteor|eclipse|constellation|supernova|spacecraft|astronomy)'),
 ('military', r'(military|soldier|army|weapon|rifle|artillery|tank|missile|combat|troop|battalion|sergeant|general|battle|siege|ammunition|navy|infantry|cavalry|grenade|bayonet|barracks|warfare|warrior)'),
 ('defense', r'(defense|defence|armor|armour|shield|guard|patrol|fortress|fortif|sentry|sentinel|garrison|watchtower|safeguard|protection|bulletproof)'),
 ('government', r'(government|parliament|congress|senate|minister|president|election|vote|policy|citizen|senator|mayor|diplomat|treaty|constitution|bureau|legislat|political|politician|cabinet|authority|republic|monarchy|democracy|coup|embassy|referendum)'),
 ('law', r'(law|court|judge|lawyer|attorney|legal|crime|criminal|justice|contract|lawsuit|trial|verdict|evidence|witness|prison|plaintiff|defendant|statute|regulation|guilty|innocent|jail|felony|misdemeanor|testimony|prosecutor|bail|parole|arbitration|notary)'),
 ('finance', r'(money|bank|finance|financial|invest|stock|bond|currency|loan|debt|mortgage|profit|capital|dividend|wealth|tax|economy|inflation|budget|interest|payment|income|expense|salary|pension|broker|portfolio|cheque|checkbook|cashier|coin|cash)'),
 ('business', r'(business|company|corporation|firm|office|manager|management|entrepreneur|negotiat|merger|startup|consultant|partnership|franchise|commerce|wholesale|enterprise|supplier|contractor|vendor|dealership|shareholder|stakeholder)'),
 ('education', r'(school|student|teacher|pupil|lesson|exam|university|college|degree|lecture|homework|curriculum|scholarship|classroom|textbook|education|academic|tuition|graduate|semester|principal|professor|notebook|blackboard|dictionary|encyclopedia|literacy|tutor)'),
 ('sports', r'(sport|athlete|team|match|championship|football|soccer|basketball|tennis|swimming|coach|stadium|referee|goal|league|medal|olympic|race|player|score|boxing|wrestling|gymnastics|athletics|marathon|cycling|volleyball|cricket|hockey|golf|skiing|judo|karate|fitness)'),
 ('music', r'(music|song|sing|singer|melody|rhythm|guitar|piano|violin|drum|band|orchestra|concert|album|lyric|choir|instrument|tune|composer|jazz|opera|flute|trumpet|cello|clarinet|symphony|note|harmony|songwriter|microphone)'),
 ('art', r'(art|artist|painting|sculpture|gallery|museum|canvas|brush|exhibition|masterpiece|aesthetic|craft|pottery|calligraph|drawing|sketch|illustration|mural|portrait|pigment|easel|carving|ceramics)'),
 ('psychology', r'(psycholog|emotion|mind|mental|behavior|behaviour|anxiety|depress|stress|personality|motivation|memory|perception|attitude|mood|confidence|trauma|therapy|cognitive|feeling|fear|anger|joy|sadness|happiness|shame|guilt|empathy|instinct|habit|willpower|consciousness|dream|nightmare|temper|patience|boredom|loneliness|jealousy|pride)'),
 ('philosophy', r'(philosoph|truth|wisdom|ethic|moral|virtue|logic|existential|metaphys|reason|belief|doctrine|principle|soul|spirit|fate|destiny|free will|skeptic|paradox|dialectic|epistem|ontology|aesthetic)'),
 ('history', r'(history|historic|ancient|medieval|century|empire|dynasty|civilization|civilisation|archaeolog|artifact|artefact|heritage|monument|kingdom|colonial|revolution|antiquit|manuscript|ancestor|pharaoh|gladiator|knight|castle|pyramid|excavation|chronicle|prehistoric|colonization|independence|rebellion)'),
 ('seasons', r'(season|summer|winter|spring|autumn|festival|celebrat|holiday|eid|birthday|anniversary|wedding|party|feast|carnival|ceremony|parade|fireworks|gift|invitation|guest)'),
 ('fashion', r'(fashion|garment|shirt|dress|trousers|pants|jacket|coat|sweater|shoe|boot|hat|cap|scarf|glove|sock|fabric|textile|silk|cotton|wool|tailor|uniform|sleeve|pocket|button|velvet|corduroy|leather|denim|jewel|necklace|bracelet|earring|ring|perfume|cosmetic|lipstick|hairstyle|barber|hairdresser|sewing|embroidery|zipper|apron|costume|outfit|wardrobe|mannequin|boutique|texture)'),
 ('colors', r'(color|colour|red|blue|green|yellow|black|white|brown|pink|purple|orange|grey|gray|shade|tint|hue|pigment|dye|bright|dark|pale|golden|silver|turquoise|beige|violet|indigo|crimson|scarlet|tan|amber)'),
 ('body', r'(body|hand|finger|foot|leg|arm|head|face|eye|ear|nose|mouth|tooth|teeth|hair|skin|heart|lung|liver|kidney|stomach|bone|muscle|blood|brain|nerve|knee|shoulder|neck|chest|wrist|thigh|ankle|elbow|thumb|tongue|lip|spine|rib|skull|vein|artery|intestine|bladder|pancreas|spleen|eyebrow|eyelash|nail|palm|heel|waist|hip|jaw|chin|forehead|cheek|fist|wrist)'),
 ('health', r'(health|healthy|illness|disease|doctor|nurse|hospital|patient|surgery|treatment|symptom|diagnos|fever|infection|wound|injur|recover|cure|clinic|medical|hygiene|vaccin|diet|nutrition|fitness|exercise|pain|ache|allergy|asthma|diabetes|cancer|tumor|tumour|fracture|bandage|thermometer|stethoscope|pharmacy|epidemic|pandemic|immune|stress|sneeze|cough|headache|nausea|fatigue|obesity|malnutrition|pregnancy|childbirth|dentist|surgeon|ambulance|paramedic)'),
 ('food', r'(food|meal|bread|meat|rice|wheat|flour|sugar|salt|spice|pepper|fruit|vegetable|apple|banana|grape|fig|olive|cheese|milk|butter|yogurt|honey|egg|soup|salad|dish|dessert|cake|pastry|coffee|tea|juice|hunger|thirst|delicious|taste|snack|breakfast|lunch|dinner|date|nuts|almond|walnut|pistachio|sesame|chickpea|lentil|bean|onion|garlic|tomato|potato|carrot|cucumber|lettuce|cabbage|spinach|pumpkin|melon|watermelon|lemon|lime|peach|pear|plum|cherry|strawberry|mango|pineapple|coconut|ghee|dough|pasta|noodle|sausage|bacon|steak|chicken|beef|lamb|mutton|goat|turkey|duck|shrimp|prawn|crab|tuna|sardine|salmon|yoghurt|cream|ice|chocolate|candy|biscuit|cookie|pie|jam|syrup|vinegar|sauce|ketchup|mayonnaise|mustard|cinnamon|ginger|saffron|cumin|coriander|mint|parsley|basil|thyme|cardamom|turmeric)'),
 ('cooking', r'(cook|chef|kitchen|boil|fry|bake|roast|grill|steam|slice|chop|dice|knead|dough|sauce|recipe|ingredient|oven|pan|pot|kettle|skillet|utensil|marinate|drain|simmer|stir|whisk|peel|grate|season|barbecue|microwave|blender|ladle|spatula|colander|griddle|toaster)'),
 ('shopping', r'(buy|purchase|sell|shop|store|market|discount|bargain|receipt|refund|cart|trolley|cashier|merchandise|retail|sale|order|deliver|price|cost|expensive|cheap|affordable|barcode|supermarket|mall|kiosk|vending|coupon|installment)'),
 ('social', r'(friend|friendship|society|social|neighbor|neighbour|community|conversation|chat|invite|guest|relationship|gathering|greet|polite|manners|colleague|acquaintance|stranger|crowd|audience|generation|citizenry|etiquette|gossip|rumor|rumour|argument|quarrel|apology|compliment|humor|humour|joke|politeness|hospitality|solidarity|cooperation|volunteer|membership|club|association|charity|donation|festivity)'),
 ('family', r'(family|mother|father|parent|son|daughter|child|baby|brother|sister|uncle|aunt|cousin|grandfather|grandmother|husband|wife|marriage|wedding|divorce|relative|twin|birth|pregnan|bride|groom|nephew|niece|widow|orphan|sibling|in-laws|household|nanny|guardian|ancestor|descendant|family|newborn|toddler|teenager|adolescent|adult|elder|childhood|parenthood)'),
 ('daily', r'(home|house|room|door|window|furniture|chair|table|bed|sofa|clock|mirror|lamp|curtain|kitchen|bathroom|carpet|pillow|blanket|drawer|shelf|courtyard|garden|clean|sweep|wash|sleep|wake|morning|evening|afternoon|routine|broom|bucket|soap|towel|toothbrush|razor|comb|hanger|cupboard|closet|wardrobe|stairs|balcony|roof|wall|floor|ceiling|key|lock|doorbell|mailbox|trash|garbage|vacuum|iron|kettle|teapot|napkin|plate|bowl|fork|spoon|knife|candle|match|lighter|umbrella|wallet|purse|backpack|suitcase|laundry|clothesline)'),
 ('animals', r'(animal|mammal|bird|fish|insect|reptile|dog|cat|horse|cow|sheep|goat|camel|lion|tiger|bear|wolf|fox|rabbit|hare|mouse|rat|snake|frog|duck|hen|chicken|bee|ant|spider|butterfly|elephant|monkey|whale|shark|eagle|owl|donkey|mule|deer|gazelle|leopard|cheetah|hyena|pet|livestock|herd|flock|nest|feather|fur|puppy|kitten|rooster|calf|lamb|colt|foal|piglet|pig|bull|ox|buffalo|giraffe|zebra|kangaroo|panda|penguin|dolphin|octopus|turtle|tortoise|lizard|crocodile|scorpion|worm|snail|beetle|moth|dragonfly|grasshopper|locust|cricket|parrot|falcon|hawk|vulture|swan|goose|peacock|pigeon|sparrow|crow|bat|hamster|squirrel|hedgehog|gazelle|antelope|rhino|hippopotamus|jellyfish|starfish|coral|seal|walrus|otter|beaver|mole|weasel|badger|raccoon|skunk)'),
 ('trades', r'(craft|craftsman|hammer|nail|screw|saw|drill|wrench|pliers|chisel|weld|carpenter|plumber|mason|blacksmith|electrician|repair|workshop|scaffold|cement|brick|ladder|shovel|axe|screwdriver|bolt|nut|washer|hinge|weld|soldering|sandpaper|paintbrush|toolbox|workbench|anvil|forge|mortar|trowel|blueprint|dismantle|assemble)'),
 ('engineering', r'(engineer|engineering|blueprint|structural|beam|concrete|steel|foundation|tolerance|hydraulic|pneumatic|gear|bearing|valve|pump|prototype|mechanical|drafting|load|strain|fatigue|cantilever|arch|girder|rivet|bolt|stress|tensile|compression|calibration|specification|tolerance)'),
 ('technology', r'(technolog|computer|internet|smartphone|tablet|laptop|software|hardware|network|server|website|email|device|gadget|digital|robot|automation|wireless|satellite|browser|printer|scanner|keyboard|mouse|monitor|router|modem|cloud|app|platform|update|download|upload|install|backup|virus|firewall)'),
 ('science', r'(science|scientist|experiment|laborator|hypothesis|theory|research|observation|measurement|scientific|discovery|phenomenon|empirical|analysis|microscope|apparatus|specimen|sample|peer review|methodology|conclusion|scientific)'),
 ('volunteer', r'(volunteer|charity|donat|philanthrop|altruis|compassion|mercy|benevolent|generous|kindness|humanitarian|relief|orphan|homeless|solidarity|nonprofit|fundrais|donor|shelter|aid|almsgiving|zakat|waqf)'),
]
LEX_MAP = {
 'noun.animal':'animals','noun.body':'body','noun.food':'food','noun.plant':'environment','noun.location':'travel',
 'noun.object':'daily','noun.artifact':'trades','noun.substance':'chemistry','noun.time':'daily',
 'noun.communication':'media','noun.cognition':'psychology','noun.feeling':'psychology','noun.motive':'psychology',
 'noun.act':'daily','noun.event':'seasons','noun.group':'social','noun.phenomenon':'climate',
 'noun.possession':'finance','noun.quantity':'math','noun.state':'psychology','noun.attribute':'basics',
 'noun.process':'basics','noun.shape':'math','noun.Tops':'basics','noun.person':'social','noun.relation':'basics',
 'verb.motion':'transport','verb.communication':'media','verb.cognition':'psychology','verb.social':'social',
 'verb.creation':'art','verb.change':'basics','verb.stative':'basics','verb.possession':'finance','verb.contact':'daily',
 'verb.perception':'psychology','verb.emotion':'psychology','verb.consumption':'food','verb.body':'health',
 'verb.competition':'sports','verb.weather':'climate','verb.political':'government','verb.ditransitive':'basics',
 'adj.all':'basics','adj.pert':'basics','adj.ppl':'basics','adv.all':'basics','verb.touch':'daily','verb.rain':'climate',
 'noun.feeling ':'psychology','verb.social ':'social',
}
EMOJI_BY_CAT = {
 'animals':'🐾','body':'🫀','food':'🍽️','health':'🩺','family':'👨‍👩‍👧','law':'⚖️','finance':'💰','business':'💼',
 'education':'🎓','transport':'🚌','technology':'💻','energy':'⚡','environment':'🌿','military':'🎖️','defense':'🛡️',
 'government':'🏛️','music':'🎼','art':'🎨','sports':'🏅','psychology':'🧠','social':'🤝','daily':'🏠','space':'🌌',
 'history':'🏺','cooking':'🍳','shopping':'🛍️','travel':'🧳','fashion':'👗','colors':'🎨','math':'📐','physics':'⚛️',
 'chemistry':'🧪','biology':'🧬','electronics':'🔌','gaming':'🎮','photography':'📸','insurance':'📄','pharmacy':'💊',
 'hospitality':'🏨','agriculture':'🌾','coding':'⌨️','dataai':'🤖','accounting':'🧾','realestate':'🏘️','cars':'🚙',
 'hr':'👥','marketing':'📣','media':'📻','logistics':'🚚','aviation':'✈️','umrah':'🕌','volunteer':'💛','climate':'🌦️',
 'digital':'🔐','philosophy':'🕯️','seasons':'🎉','trades':'🔨','engineering':'🏗️','cinema':'🎬','basics':'📘',
 'science':'🔬','nature':'🏞️','oilgas':'🛢️',
}
EMOJI_WORD = [
 (r'^dog|^puppy','🐕'),(r'^cat|^kitten','🐈'),(r'^horse','🐎'),(r'^cow|^cattle','🐄'),(r'^sheep|^ram','🐑'),
 (r'^goat','🐐'),(r'^camel','🐪'),(r'^lion','🦁'),(r'^tiger','🐅'),(r'^bear','🐻'),(r'^wolf','🐺'),(r'^fox','🦊'),
 (r'^rabbit|^hare','🐇'),(r'^mouse|^rat','🐁'),(r'^snake','🐍'),(r'^frog','🐸'),(r'peacock','🦚'),(r'^bird|^eagle|^owl|^dove|^pigeon|^sparrow|^falcon|^parrot','🐦'),
 (r'^fish|^whale|^shark|^salmon|^tuna','🐟'),(r'^bee|honey','🐝'),(r'^butterfly','🦋'),(r'^ant','🐜'),(r'^spider','🕷️'),
 (r'^elephant','🐘'),(r'^monkey','🐒'),(r'^bread|^loaf','🍞'),(r'^rice','🍚'),(r'^soup','🍲'),(r'^meat|^beef|^lamb|^steak','🥩'),
 (r'^fruit','🍎'),(r'^vegetable','🥬'),(r'^cheese','🧀'),(r'^milk','🥛'),(r'^honey','🍯'),(r'^egg','🥚'),
 (r'^coffee','☕'),(r'^tea','🍵'),(r'^juice','🧃'),(r'^cake','🍰'),(r'^salt|^pepper|^spice|cinnamon|saffron|cumin','🧂'),
 (r'^water|^river|^sea|^ocean|^lake|^rain|^wave','💧'),(r'^house|^home|^room|^apartment|^building|^roof','🏠'),
 (r'^car|^automobile|^sedan','🚗'),(r'^bus','🚌'),(r'^train|^railway','🚆'),(r'^ship|^boat|^vessel','🚢'),
 (r'^plane|^aircraft|^jet','✈️'),(r'^bicycle|^bike','🚲'),(r'^truck|^lorry','🚚'),(r'^rocket|^missile','🚀'),
 (r'^money|^cash|^coin|^banknote','💰'),(r'^gold','🥇'),(r'^silver','🥈'),(r'^diamond|^jewel|^necklace|^bracelet|^earring','💎'),
 (r'^book|^novel|^textbook|^dictionary|^encyclopedia','📖'),(r'^pen|^pencil','✏️'),(r'^letter|^envelope|^mail','✉️'),(r'^newspaper','📰'),
 (r'^clock|^watch','⌚'),(r'^star|^galaxy','🌟'),(r'^sun','☀️'),(r'^moon','🌙'),(r'^planet','🪐'),
 (r'^computer|^laptop','💻'),(r'^phone|^telephone|^smartphone','📱'),(r'^camera','📷'),(r'^television','📺'),
 (r'^fire|^flame|^burn','🔥'),(r'^tree|^forest','🌳'),(r'^flower','🌸'),(r'^plant|^herb|^seed','🌱'),
 (r'^mountain','⛰️'),(r'^desert','🏜️'),(r'^island','🏝️'),(r'^wind','💨'),(r'^snow|^ice','❄️'),
 (r'^heart','❤️'),(r'^eye','👁️'),(r'^hand|^finger','🖐️'),(r'^foot|^leg','🦵'),(r'^tooth|^teeth','🦷'),
 (r'^baby','👶'),(r'^family','👨‍👩‍👧'),(r'^friend','🤝'),(r'^teacher','👩‍🏫'),(r'^doctor|^nurse','🩺'),
 (r'^hammer|^tool|^screwdriver|^wrench|^pliers','🔨'),(r'^key','🔑'),(r'^door','🚪'),(r'^window','🪟'),(r'^chair|^seat','🪑'),
 (r'^bed','🛏️'),(r'^knife','🔪'),(r'^spoon|^fork','🍴'),(r'^bag|luggage|baggage|suitcase','🎒'),(r'^shoe|^boot','👟'),
 (r'^shirt|^dress|^cloth|^garment|^jacket|^coat','👕'),(r'^hat|^cap','🎩'),(r'^garden|^farm','🌾'),(r'^ball','⚽'),
 (r'^music|^song|^melody|^guitar|^piano','🎵'),(r'^paint|^art|^brush','🎨'),(r'^film|^movie|^cinema','🎬'),(r'^game|^toy|^puzzle','🎮'),
 (r'^mirror','🪞'),(r'^lamp|^candle','🕯️'),(r'^soap','🧼'),(r'^towel','🧺'),(r'^broom','🧹'),(r'^umbrella','☂️'),
]

def head_pos(w):
    return head_pos.cache.get(w) if False else None

import functools
@functools.lru_cache(maxsize=200000)
def wn_lex(w):
    try:
        s = wn.synsets(w)
        return s[0].lexname() if s else None
    except Exception:
        return None

_TOKEN_CACHE = {}
def _rule_tokens(pat):
    if pat in _TOKEN_CACHE: return _TOKEN_CACHE[pat]
    toks = [t for t in pat.split('|')]
    _TOKEN_CACHE[pat] = toks
    return toks

def _match_head(w, pat):
    for tok in _rule_tokens(pat):
        tok = tok.strip()
        if not tok: continue
        if w == tok: return True
        if len(tok) >= 6 and w.startswith(tok) and len(w) - len(tok) <= 4: return True
        if len(tok) >= 6 and w.endswith(tok) and len(w) - len(tok) <= 3: return True
    return False

STRONG_LEX = {
 'noun.animal':'animals','noun.body':'body','noun.food':'food','noun.plant':'nature','noun.phenomenon':'nature',
 'noun.substance':'chemistry','noun.possession':'finance','noun.communication':'media','noun.feeling':'psychology',
 'noun.cognition':'psychology','noun.motive':'psychology','noun.event':'seasons','noun.group':'social',
 'noun.person':'social','noun.artifact':'daily','noun.object':'daily','noun.location':'travel','noun.time':'daily',
 'noun.quantity':'math','noun.shape':'basics','verb.body':'health','verb.consumption':'food','verb.competition':'sports',
 'verb.creation':'art','verb.communication':'media','verb.cognition':'psychology','verb.emotion':'psychology',
 'verb.motion':'transport','verb.perception':'psychology','verb.possession':'finance','verb.social':'social',
 'verb.weather':'climate','verb.political':'government','adj.all':'basics','adj.pert':'basics','adv.all':'basics',
 'adj.ppl':'basics','verb.stative':'basics','verb.change':'basics','verb.contact':'daily','verb.creation ':'art',
}
TECH_PHRASES = [
 (r'\b(crude oil|natural gas|refinery|drilling rig|petroleum)\b', 'oilgas'),
 (r'\b(insur\w* policy|premium|indemnity|underwriting)\b', 'insurance'),
 (r'\b(supply chain|warehouse|freight|cargo|shipment)\b', 'logistics'),
 (r'\b(aircraft|airplane|aeronautic|aviation|runway)\b', 'aviation'),
 (r'\b(legal document|court of law|statute|lawsuit)\b', 'law'),
 (r'\b(computer program|source code|algorithm|software)\b', 'coding'),
 (r'\b(human resources|job application|employment contract)\b', 'hr'),
 (r'\b(balanced diet|physical exercise|medical treatment)\b', 'health'),
 (r'\b(crop|cultivat\w*|livestock|harvest)\b', 'agriculture'),
 (r'\b(place of worship|religious|pilgrimage)\b', 'umrah'),
 (r'\b(photograph\w*|camera lens|aperture)\b', 'photography'),
 (r'\b(accounting|bookkeeping|financial statement)\b', 'accounting'),
 (r'\b(marketing|advertisement|advertising campaign)\b', 'marketing'),
 (r'\b(real estate|property|tenancy|lease)\b', 'realestate'),
 (r'\b(parliament|government|election|politic\w*)\b', 'government'),
 (r'\b(soldier|military|warfare|weapon)\b', 'military'),
 (r'\b(circuit|voltage|semiconductor|electronic)\b', 'electronics'),
 (r'\b(disease|illness|symptom|medical)\b', 'health'),
 (r'\b(chemical element|molecule|compound|acid)\b', 'chemistry'),
 (r'\b(planet|galaxy|astronom\w*|spacecraft)\b', 'space'),
]

def classify(w, gloss, pos):
    lw = w.lower()
    for cid, pat in HEAD_RULES:
        if _match_head(lw, pat):
            return cid
    g = (gloss or '').lower()
    for pat, cid in TECH_PHRASES:
        if re.search(pat, g): return cid
    lx = wn_lex(lw)
    if lx in STRONG_LEX: return STRONG_LEX[lx]
    if lw.endswith('s') and len(lw) > 4:
        for cid, pat in HEAD_RULES:
            if _match_head(lw[:-1], pat): return cid
        lx2 = wn_lex(lw[:-1])
        if lx2 in STRONG_LEX: return STRONG_LEX[lx2]
    return 'basics'

import functools
@functools.lru_cache(maxsize=200000)
def is_proper(w):
    try:
        for syn in wn.synsets(w)[:3]:
            if syn.instance_hypernyms(): return True
            name = syn.name()
            if name and '_' not in name:
                lem = name
            # أسماء العلم في wordnet تظهر عادة كلمة مفردة مع instance hypernym
    except Exception:
        pass
    return False

def emoji_for(w, gloss, cat):
    lw = w.lower()
    for pat, em in EMOJI_WORD:
        if re.search(pat, lw): return em
    return EMOJI_BY_CAT.get(cat, '📘')
