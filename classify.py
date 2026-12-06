# -*- coding: utf-8 -*-
"""Category (63) + emoji assignment for new dictionary rows."""
import json, re
from collections import Counter, defaultdict
from nltk.corpus import wordnet as wn
from wordfreq import zipf_frequency

CAT_RULES = [
 ('science', r'\b(science|scientist|experiment|laborator|hypothesis|theory|research|observation|measurement|scientific|discovery|phenomenon|empirical|analysis|microscope|telescope|apparatus|data collection)\b'),
 ('nature', r'\b(landscape|wildlife|wilderness|hill|valley|cliff|cave|canyon|meadow|prairie|jungle|swamp|coast|shore|peninsula|stream|waterfall|breeze|scent|landscape|natural)\b'),
 ('defense', r'\b(defen[cs]e|armor|armour|shield|guard|patrol|barrack|fortress|fortif|sentry|sentinel|garrison|watchtower|security force|artillery|ammunition|combat|warrior|knight)\b'),
 ('fashion', r'\b(fashion|style|trend|elegant|wardrobe|designer|couture|runway model|accessor|garment|couturier|glamour|chic|apparel|boutique|mannequin|outfit)\b'),
 ('oilgas', r'\b(petroleum|crude oil|refinery|refine|drilling|derrick|pipeline|barrel|offshore rig|natural gas|diesel|gasoline|lubricant|kerosene|petrochemical|reservoir|oil field)\b'),
 ('volunteer', r'\b(volunteer|charity|donat|philanthrop|altruis|compassion|mercy|benevolent|generous|kindness|humanitarian|relief|orphan|homeless|solidarity|nonprofit|fundrais)\b'),
 ('accounting', r'\b(account|accountant|ledger|audit|debit|credit|invoice|balance|bookkeep|asset|liabilit|depreciation|revenue|fiscal|payroll|voucher|reconcil|financial statement|profit and loss|expenditure|budget|cost accounting)\b'),
 ('logistics', r'\b(cargo|freight|warehous|shipment|logistic|consignment|pallet|inventory|supply chain|delivery|dispatch|courier|container|loading|unloading|distribution|fleet|tracking|storeroom|stock)\b'),
 ('dataai', r'\b(algorithm|neural|machine learning|artificial intelligence|dataset|classifier|regression|predictive|deep learning|training data|inference|model|automation|pattern recognition|big data|analytics|statistic model)\b'),
 ('insurance', r'\b(insur|premium|claim|indemn|coverage|underwrit|deductible|liability|actuar|reimburse|policyholder|accident cover|compensation|risk assessment)\b'),
 ('hr', r'\b(employee|employer|recruit|hiring|salary|wage|career|human resources|vacancy|resume|workforce|payroll|personnel|appraisal|onboarding|promotion|resignation|attendance|overtime|contract worker)\b'),
 ('electronics', r'\b(circuit|voltage|resistor|capacitor|transistor|semiconductor|chip|microchip|solder|diode|motherboard|antenna|cable|socket|oscilloscope|amplifier|conductive|insulator|relay|fuse)\b'),
 ('marketing', r'\b(marketing|advertis|campaign|brand|customer|consumer|promotion|slogan|publicity|audience|sponsor|market share|survey|target market|billboard|loyalty|sales pitch|copywriting)\b'),
 ('digital', r'\b(password|encrypt|cyber|hacking|malware|firewall|privacy|phishing|virus|authentication|breach|spyware|secure|login|username|two-factor|ransomware|digital signature|cloud storage|backup)\b'),
 ('cinema', r'\b(film|movie|cinema|actor|actress|director|screenplay|scene|script|box office|documentary|trailer|studio|premiere|cast|sequel|subtitle|dubbing|montage|cinematograph)\b'),
 ('umrah', r'\b(pilgrim|hajj|umrah|mosque|prayer|worship|sacred|holy|faith|religio|god|heaven|paradise|ritual|fasting|charity|quran|prophet)\b'),
 ('pharmacy', r'\b(medicine|medication|drug|dose|pill|tablet|pharmac|prescription|vitamin|injection|antibiotic|ointment|syrup|vaccine|remedy)\b'),
 ('insurance', r'\b(insur|policy|premium|claim|indemn|coverage|underwrit|deductible|liability)\b'),
 ('aviation', r'\b(aircraft|airplane|airport|pilot|flight|aviation|runway|jet|cockpit|airline|aeroplane|helicopter|hangar|turbulence)\b'),
 ('logistics', r'\b(cargo|freight|warehous|shipment|logistic|consignment|pallet|inventory|supply chain|delivery|dispatch|courier)\b'),
 ('marketing', r'\b(marketing|advertis|campaign|brand|customer|consumer|promotion|slogan|publicity|market research|audience|sponsor)\b'),
 ('hr', r'\b(employee|employer|recruit|hiring|salary|wage|career|human resources|vacancy|resume|interview|workforce|payroll|labour union|personnel)\b'),
 ('accounting', r'\b(accounting|ledger|audit|debit|credit|invoice|balance sheet|bookkeep|asset|liabilit|depreciation|revenue|tax return|fiscal)\b'),
 ('realestate', r'\b(property|real estate|rent|lease|tenant|landlord|mortgage|apartment|estate|premises|deed|condominium|housing)\b'),
 ('cars', r'\b(car|vehicle|automobile|engine|tire|tyre|brake|gearbox|clutch|steering|bonnet|hood|petrol|fuel pump|dashboard|sedan|van)\b'),
 ('dataai', r'\b(algorithm|neural|machine learning|artificial intelligence|dataset|classifier|regression|predictive|deep learning|training data|inference|model)\b'),
 ('coding', r'\b(code|program|software|programmer|compiler|function|variable|debug|syntax|script|api|librar|bug|runtime|repository|database)\b'),
 ('digital', r'\b(password|encrypt|cyber|hacking|malware|firewall|privacy|phishing|virus|authentication|breach|spyware|secure|login)\b'),
 ('electronics', r'\b(circuit|voltage|resistor|capacitor|transistor|semiconductor|chip|microchip|solder|pcb|diode|motherboard|antenna|cable|socket)\b'),
 ('gaming', r'\b(game|gaming|player|quest|level|arcade|console|joystick|gameplay|score|tournament|puzzle|board game|dice|virtual)\b'),
 ('photography', r'\b(photograph|camera|lens|aperture|shutter|exposure|photographer|tripod|portrait|selfie|flash|negative|pixel|resolution|zoom)\b'),
 ('cinema', r'\b(film|movie|cinema|actor|actress|director|screenplay|scene|script|box office|documentary|trailer|studio|premiere|audience|cast)\b'),
 ('media', r'\b(news|journal|newspaper|magazine|broadcast|press|reporter|headline|editor|television|radio|channel|media|article|interview)\b'),
 ('hospitality', r'\b(hotel|guest|reception|concierge|booking|reservation|tourism|tourist|waiter|restaurant|menu|service|suite|lobby|resort)\b'),
 ('travel', r'\b(travel|trip|journey|tourist|visa|passport|luggage|baggage|itinerary|souvenir|holiday|vacation|sightseeing|guidebook|destination)\b'),
 ('transport', r'\b(transport|traffic|highway|motorway|station|platform|railway|railroad|subway|metro|traffic jam|commut|pedestrian|junction|vehicle)\b'),
 ('agriculture', r'\b(farm|farmer|crop|harvest|irrigat|fertiliz|pesticide|livestock|plough|plow|tractor|wheat|barley|orchard|greenhouse|agricultur|granary|sowing)\b'),
 ('environment', r'\b(nature|forest|river|ocean|ecosystem|wildlife|pollution|recycl|habitat|conservation|biodiversity|desert|mountain|soil|wetland|species)\b'),
 ('climate', r'\b(climate|global warming|greenhouse gas|drought|flood|hurricane|cyclone|storm|temperature|humidity|monsoon|glacier|emission)\b'),
 ('energy', r'\b(oil|petroleum|refinery|diesel|gasoline|petrol|natural gas|solar|wind turbine|nuclear|generator|electricity|power plant|renewable|coal|pipeline|fuel)\b'),
 ('physics', r'\b(physics|force|velocity|acceleration|momentum|gravity|friction|mass|energy|wavelength|frequency|thermodynam|quantum|relativity|pressure|density|magnetic|lens|optic)\b'),
 ('chemistry', r'\b(chemistry|chemical|molecule|atom|acid|alkali|compound|reaction|solution|element|periodic table|isotope|oxidation|catalyst|solvent|salt|gas)\b'),
 ('biology', r'\b(biology|cell|gene|dna|protein|enzyme|organism|bacteria|virus|evolution|species|chromosome|metabolism|tissue|hormone|microbe)\b'),
 ('math', r'\b(number|arithmetic|algebra|geometry|equation|fraction|decimal|percent|multiply|divide|subtract|addition|triangle|polygon|radius|diameter|calculus|statistic|average|total sum)\b'),
 ('space', r'\b(space|astronaut|planet|galaxy|comet|asteroid|orbit|telescope|satellite|nebula|cosmic|universe|rocket|lunar|solar system|meteor|eclipse)\b'),
 ('military', r'\b(military|soldier|army|weapon|rifle|artillery|tank|missile|combat|troop|battalion|sergeant|general|war|battle|defen[cs]e|siege|ammunition|uniform|navy)\b'),
 ('government', r'\b(government|parliament|congress|senate|minister|president|election|vote|policy|citizen|senator|mayor|diplomat|treaty|constitution|bureau|official|legislat|political|cabinet|authority)\b'),
 ('law', r'\b(law|court|judge|lawyer|attorney|legal|crime|criminal|justice|contract|lawsuit|trial|verdict|evidence|witness|prison|plaintiff|defendant|statute|regulation|guilty|innocent)\b'),
 ('finance', r'\b(money|bank|finance|financial|invest|stock|bond|currency|interest rate|loan|debt|mortgage|profit|capital|dividend|exchange rate|wealth|tax|economy|inflation|budget)\b'),
 ('business', r'\b(business|company|corporation|firm|office|manager|management|entrepreneur|negotiat|merger|startup|consultant|board of directors|partnership|franchise|commerce|wholesale|enterprise)\b'),
 ('education', r'\b(school|student|teacher|pupil|lesson|exam|university|college|degree|lecture|homework|curriculum|scholarship|classroom|textbook|education|academic|tuition|graduate|semester|study)\b'),
 ('sports', r'\b(sport|athlete|team|match|tournament|championship|football|soccer|basketball|tennis|swimming|coach|stadium|referee|goal|league|medal|olympic|race|player|score)\b'),
 ('music', r'\b(music|song|sing|singer|melody|rhythm|guitar|piano|violin|drum|band|orchestra|concert|album|lyric|choir|instrument|tune|composer|jazz|opera)\b'),
 ('art', r'\b(art|artist|painting|sculpture|gallery|museum|canvas|brush|portrait|exhibition|masterpiece|aesthetic|craft|pottery|calligraph|drawing|sketch|illustration)\b'),
 ('psychology', r'\b(psycholog|emotion|feel|mind|mental|behavior|behaviour|anxiety|depress|stress|personality|motivation|memory|perception|attitude|mood|confidence|trauma|therapy|cognitive)\b'),
 ('philosophy', r'\b(philosoph|truth|wisdom|ethic|moral|virtue|logic|existential|metaphys|reason|consciousness|belief|doctrine|principle|meaning of life|thinker)\b'),
 ('history', r'\b(history|historic|ancient|medieval|century|empire|dynasty|civilization|civilisation|archaeolog|artifact|artefact|heritage|monument|kingdom|colonial|revolution|antiquit|manuscript|ancestor)\b'),
 ('seasons', r'\b(season|summer|winter|spring|autumn|festival|celebrat|holiday|eid|christmas|birthday|anniversary|wedding|party|feast|carnival)\b'),
 ('fashion', r'\b(cloth|clothing|garment|shirt|dress|trousers|pants|jacket|coat|sweater|shoe|boot|hat|cap|scarf|glove|sock|fabric|textile|silk|cotton|wool|tailor|fashion|wear|uniform|sleeve|pocket|button)\b'),
 ('colors', r'\b(color|colour|red|blue|green|yellow|black|white|brown|pink|purple|orange|grey|gray|shade|tint|hue|pigment|dye|paint|bright|dark|pale|golden|silver)\b'),
 ('body', r'\b(body|hand|finger|foot|leg|arm|head|face|eye|ear|nose|mouth|tooth|teeth|hair|skin|heart|lung|liver|kidney|stomach|bone|muscle|blood|brain|nerve|knee|shoulder|neck|chest|wrist|thigh|ankle|elbow|thumb|tongue|lip)\b'),
 ('health', r'\b(health|healthy|illness|disease|doctor|nurse|hospital|patient|surgery|treatment|symptom|diagnos|fever|infection|wound|injur|recover|cure|clinic|medical|hygiene|vaccin|diet|nutrition|fitness|exercise)\b'),
 ('food', r'\b(food|meal|bread|meat|fish|rice|wheat|flour|sugar|salt|spice|pepper|fruit|vegetable|apple|banana|orange|grape|fig|date|olive|cheese|milk|butter|yogurt|honey|egg|soup|salad|dish|dessert|cake|pastry|coffee|tea|juice|hunger|thirst|delicious|taste|snack|breakfast|lunch|dinner)\b'),
 ('cooking', r'\b(cook|chef|kitchen|boil|fry|bake|roast|grill|steam|slice|chop|dice|knead|dough|sauce|recipe|ingredient|oven|pan|pot|kettle|skillet|utensil|season|marinate|drain|simmer|stir)\b'),
 ('shopping', r'\b(buy|purchase|sell|shop|store|market|price|discount|bargain|receipt|refund|cart|trolley|cashier|brand|customer|merchandise|retail|wholesale|sale|order|deliver)\b'),
 ('social', r'\b(friend|friendship|society|social|neighbor|neighbour|community|conversation|chat|invite|guest|hospitality|relationship|gathering|together|greet|polite|manners|conversation|company|colleague)\b'),
 ('family', r'\b(family|mother|father|parent|son|daughter|child|baby|brother|sister|uncle|aunt|cousin|grandfather|grandmother|husband|wife|marriage|wedding|divorce|relative|twin|birth|pregnan|bride|groom)\b'),
 ('daily', r'\b(home|house|room|door|window|furniture|chair|table|bed|sofa|clock|mirror|lamp|curtain|kitchen|bathroom|carpet|pillow|blanket|drawer|shelf|courtyard|garden|clean|sweep|wash|sleep|wake|morning|evening|afternoon|routine)\b'),
 ('animals', r'\b(animal|mammal|bird|fish|insect|reptile|dog|cat|horse|cow|sheep|goat|camel|lion|tiger|bear|wolf|fox|rabbit|hare|mouse|rat|snake|frog|duck|hen|chicken|bee|ant|spider|butterfly|elephant|monkey|whale|shark|eagle|owl|donkey|mule|deer|gazelle|leopard|cheetah|hyena|pet|livestock|herd|flock|nest|feather|fur)\b'),
 ('trades', r'\b(craft|craftsman|tool|hammer|nail|screw|saw|drill|wrench|pliers|chisel|welding|solder|carpenter|plumber|mason|blacksmith|electrician|repair|workshop|scaffold|cement|brick|ladder|shovel|axe)\b'),
 ('engineering', r'\b(engineer|engineering|blueprint|structural|beam|concrete|steel|foundation|tolerance|hydraulic|pneumatic|torque|gear|bearing|valve|pump|turbine|mechanical|civil engineering|drafting|prototype|tolerance)\b'),
 ('technology', r'\b(technolog|computer|internet|smartphone|tablet|laptop|software|hardware|network|server|website|email|device|gadget|digital|robot|automation|wireless|satellite|app|browser)\b'),
]
LEX_MAP = {
 'noun.animal':'animals','noun.body':'body','noun.food':'food','noun.person':'social','noun.plant':'environment',
 'noun.location':'travel','noun.object':'daily','noun.artifact':'trades','noun.substance':'chemistry',
 'noun.time':'daily','noun.communication':'media','noun.cognition':'psychology','noun.feeling':'psychology',
 'noun.motive':'psychology','noun.act':'daily','noun.event':'seasons','noun.group':'social','noun.phenomenon':'climate',
 'noun.possession':'finance','noun.quantity':'math','noun.relation':'basics','noun.state':'basics','noun.attribute':'basics',
 'noun.process':'basics','noun.shape':'math','noun.Tops':'basics','noun.animal ':'animals',
 'verb.motion':'transport','verb.communication':'media','verb.cognition':'psychology','verb.social':'social',
 'verb.creation':'art','verb.change':'basics','verb.stative':'basics','verb.possession':'finance','verb.contact':'daily',
 'verb.perception':'psychology','verb.emotion':'psychology','verb.consumption':'food','verb.body':'health',
 'verb.competition':'sports','verb.weather':'climate','verb.weather ':'climate','verb.political':'government',
 'adj.all':'basics','adj.pert':'basics','adj.ppl':'basics','adv.all':'basics','adj.pert ':'basics',
}
EMOJI_BY_CAT = {
 'animals':'🐾','body':'🖐️','food':'🍽️','health':'🩺','family':'👨‍👩‍👧','law':'⚖️','finance':'💰','business':'💼',
 'education':'🎓','transport':'🚍','technology':'💻','energy':'⚡','environment':'🌿','military':'⚔️','government':'🏛️',
 'music':'🎵','art':'🎨','sports':'🏆','psychology':'🧠','social':'🤝','daily':'🏠','space':'🌌','history':'📜',
 'cooking':'🍳','shopping':'🛒','travel':'🧳','clothing':'👕','colors':'🎨','math':'📐','physics':'⚛️','chemistry':'🧪',
 'biology':'🧬','electronics':'🔌','gaming':'🎮','photography':'📷','insurance':'🛡️','pharmacy':'💊','hospitality':'🏨',
 'agriculture':'🌾','coding':'⌨️','dataai':'🤖','accounting':'🧮','realestate':'🏘️','cars':'🚙','hr':'👥',
 'marketing':'📣','media':'📺','logistics':'🚚','aviation':'✈️','umrah':'🕌','volunteer':'💛','climate':'🌡️',
 'digital':'🔒','philosophy':'📜','seasons':'🎉','trades':'🔧','engineering':'🏗️','cinema':'🎬','basics':'📘',
 'science':'🔬','nature':'🌿','oilgas':'🛢️','defense':'🛡️','fashion':'👗','psychology ':'🧠',
}
EMOJI_WORD = [
 (r'\b(dog|puppy)','🐕'),(r'\b(cat|kitten)','🐈'),(r'\b(horse)','🐎'),(r'\b(cow|cattle)','🐄'),(r'\b(sheep|ram)','🐑'),
 (r'\b(goat)','🐐'),(r'\b(camel)','🐪'),(r'\b(lion)','🦁'),(r'\b(tiger)','🐅'),(r'\b(bear)','🐻'),(r'\b(wolf)','🐺'),
 (r'\b(fox)','🦊'),(r'\b(rabbit|hare)','🐇'),(r'\b(mouse|rat)','🐁'),(r'\b(snake)','🐍'),(r'\b(frog)','🐸'),
 (r'\b(bird|eagle|owl|dove|pigeon|sparrow|falcon)','🐦'),(r'\b(fish|whale|shark)','🐟'),(r'\b(bee|honeybee)','🐝'),
 (r'\b(butterfly)','🦋'),(r'\b(ant)','🐜'),(r'\b(spider)','🕷️'),(r'\b(elephant)','🐘'),(r'\b(monkey)','🐒'),
 (r'\b(bread|loaf)','🍞'),(r'\b(rice)','🍚'),(r'\b(soup)','🍲'),(r'\b(meat)','🥩'),(r'\b(fruit)','🍎'),
 (r'\b(vegetable)','🥬'),(r'\b(cheese)','🧀'),(r'\b(milk)','🥛'),(r'\b(honey)','🍯'),(r'\b(egg)','🥚'),
 (r'\b(coffee)','☕'),(r'\b(tea)','🍵'),(r'\b(juice)','🧃'),(r'\b(cake)','🍰'),(r'\b(salt|pepper|spice)','🧂'),
 (r'\b(water|river|sea|ocean|lake|rain|wave)','💧'),(r'\b(house|home|room|apartment|building|roof)','🏠'),
 (r'\b(car|automobile|sedan)','🚗'),(r'\b(bus)','🚌'),(r'\b(train|railway)','🚆'),(r'\b(ship|boat|vessel)','🚢'),
 (r'\b(plane|aircraft|jet)','✈️'),(r'\b(bicycle|bike)','🚲'),(r'\b(truck|lorry)','🚚'),(r'\b(rocket|missile)','🚀'),
 (r'\b(money|cash|coin|banknote)','💰'),(r'\b(gold)','🥇'),(r'\b(silver)','🥈'),(r'\b(diamond|jewel)','💎'),
 (r'\b(book|novel|textbook)','📖'),(r'\b(pen|pencil)','✏️'),(r'\b(letter|envelope|mail)','✉️'),(r'\b(newspaper)','📰'),
 (r'\b(clock|watch|hour)','⏰'),(r'\b(star|galaxy)','🌟'),(r'\b(sun)','☀️'),(r'\b(moon)','🌙'),(r'\b(planet)','🪐'),
 (r'\b(computer|laptop)','💻'),(r'\b(phone|telephone)','📱'),(r'\b(camera)','📷'),(r'\b(television|tv)','📺'),
 (r'\b(fire|flame|burn)','🔥'),(r'\b(tree|forest)','🌳'),(r'\b(flower)','🌸'),(r'\b(plant|herb)','🌱'),
 (r'\b(mountain)','⛰️'),(r'\b(desert)','🏜️'),(r'\b(island)','🏝️'),(r'\b(wind)','💨'),(r'\b(snow|ice)','❄️'),
 (r'\b(heart)','❤️'),(r'\b(eye)','👁️'),(r'\b(hand|finger)','🖐️'),(r'\b(foot|leg)','🦵'),(r'\b(tooth|teeth)','🦷'),
 (r'\b(baby)','👶'),(r'\b(family)','👨‍👩‍👧'),(r'\b(friend)','🤝'),(r'\b(teacher)','👩‍🏫'),(r'\b(doctor|nurse)','🩺'),
 (r'\b(hammer|tool)','🔨'),(r'\b(key)','🔑'),(r'\b(door)','🚪'),(r'\b(window)','🪟'),(r'\b(chair|seat)','🪑'),
 (r'\b(bed)','🛏️'),(r'\b(knife)','🔪'),(r'\b(spoon|fork)','🍴'),(r'\b(bag|luggage)','🎒'),(r'\b(shoe)','👟'),
 (r'\b(shirt|dress|cloth)','👕'),(r'\b(hat|cap)','🎩'),(r'\b(garden|farm)','🌾'),(r'\b(seed)','🌰'),
 (r'\b(ball)','⚽'),(r'\b(music|song)','🎵'),(r'\b(paint|art)','🎨'),(r'\b(film|movie)','🎬'),(r'\b(game|toy)','🎮'),
]

def wn_lex(word):
    try:
        syns = wn.synsets(word)
        if syns: return syns[0].lexname()
    except Exception:
        pass
    return None

def classify(row):
    text = f"{row['w']} {row['gloss'] or ''}".lower()
    for cid, pat in CAT_RULES:
        if re.search(pat, text): return cid
    lx = wn_lex(row['w'])
    if lx and lx in LEX_MAP: return LEX_MAP[lx]
    return 'basics'

def emoji_for(row, cat):
    text = f"{row['w']} {row['gloss'] or ''}".lower()
    for pat, em in EMOJI_WORD:
        if re.search(pat, text): return em
    return EMOJI_BY_CAT.get(cat, '📘')

if __name__ == '__main__':
    rows = json.load(open('rows_v4.json'))
    for r in rows:
        r['cat'] = classify(r)
        r['emoji'] = emoji_for(r, r['cat'])
    c = Counter(r['cat'] for r in rows)
    print(len(rows), 'rows,', len(c), 'categories')
    print(c.most_common())
    json.dump(rows, open('rows_v4c.json','w'), ensure_ascii=False)
