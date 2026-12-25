import os, io, re, json, math, random, wave, subprocess, datetime, itertools, glob
import xml.etree.ElementTree as ET
import numpy as np, requests
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SEC, SR = 1080, 1920, 30, 6, 44100
INK, BG, RAY, GOLD = '#22223B', '#FFF8EC', '#FFF0D6', '#FFD43B'
C = ['#FF5A5F', '#FF8A3D', '#FFB000', '#12B886', '#228BE6', '#7950F2']
YEAR = datetime.date.today().year

# ---------- content ----------
ROUNDS = [('gdp','ECONOMY'), ('rich','GDP PER PERSON'), ('mil','MILITARY BUDGET'), ('life','LIFE EXPECTANCY'), ('net','INTERNET USE')]
GROUPS = {
    'World':  'US CN IN RU BR JP DE GB FR SA TR KR ID MX CA'.split(),
    'Arab':   'SA AE EG DZ MA IQ QA KW OM JO TN LB BH LY'.split(),
    'Western':'US CA GB FR DE IT ES AU NL SE NO CH PL'.split(),
    'Asian':  'CN IN JP KR ID PK BD VN TH PH MY SG'.split(),
    'European':('AL AD AT BY BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LI LT LU MT MD MC ME '
                 'NL MK NO PL PT RO RU SM RS SK SI ES SE CH UA GB XK').split(),
}
# rankings must use FULL membership; GROUPS above is only for picking duels
MEMBERS = {
    'Arab': 'SA AE EG DZ MA IQ QA KW OM JO TN LB BH LY SD MR YE SY SO DJ KM PS'.split(),
    'Asian': 'AF AM AZ BH BD BT BN KH CN CY GE IN ID IR IQ IL JP JO KZ KW KG LA LB MY MV MN MM NP KP OM PK PH PS QA SA SG KR LK SY TJ TH TL TM AE UZ VN YE'.split(),
    'Western': 'US CA GB FR DE IT ES AU NZ NL BE AT IE DK SE NO FI IS CH PT GR PL LU'.split(),
    'European': GROUPS['European'],
}
WHERE = {'World':'in the World', 'Arab':'in the Arab World', 'Western':'in the West', 'Asian':'in Asia', 'European':'in Europe'}
# indicator: (World Bank code, title, unit, mood)
IND = {
    'jobless': ('SL.UEM.1524.ZS', 'Highest Youth Unemployment', '%', 'hype'),
    'inflation': ('FP.CPI.TOTL.ZG', 'Highest Inflation', '%', 'hype'),
    'mil':  ('MS.MIL.XPND.CD', 'Biggest Military Budgets', '$', 'war'),
    'army': ('MS.MIL.TOTL.P1', 'Biggest Armed Forces', '', 'war'),
    'gdp':  ('NY.GDP.MKTP.CD', 'Biggest Economies', '$', 'hype'),
    'rich': ('NY.GDP.PCAP.CD', 'Highest GDP Per Person', '$', 'hype'),
    'pop':  ('SP.POP.TOTL', 'Most Populated', '', 'hype'),
    'area': ('AG.LND.TOTL.K2', 'Largest By Land Area', 'km²', 'chill'),
    'life': ('SP.DYN.LE00.IN', 'Longest Life Expectancy', 'yrs', 'chill'),
    'net':  ('IT.NET.USER.ZS', 'Most Online', '%', 'hype'),
    'tour': ('ST.INT.ARVL', 'Most Visited', '', 'chill'),
}
NAMES = {'US':'USA','GB':'UK','AE':'UAE','SA':'Saudi Arabia','KR':'South Korea','RU':'Russia','EG':'Egypt','CN':'China','TR':'Turkey','IN':'India','BR':'Brazil','JP':'Japan','DE':'Germany','FR':'France','ID':'Indonesia','MX':'Mexico','SK':'Slovakia','AU':'Australia','CA':'Canada'}
STATES = {
    'states_area': ('Largest US States', 'sq mi', 'US Census Bureau', [('Alaska',665384),('Texas',268596),('California',163695),('Montana',147040),('New Mexico',121590),('Arizona',113990),('Nevada',110572),('Colorado',104094),('Oregon',98379),('Wyoming',97813)]),
    'states_pop': ('Most Populated US States', '', 'US Census 2020', [('California',39538223),('Texas',29145505),('Florida',21538187),('New York',20201249),('Pennsylvania',13002700),('Illinois',12812508),('Ohio',11799448),('Georgia',10711908),('North Carolina',10439388),('Michigan',10077331)]),
}
ABBR = {'Alaska':'ak','Texas':'tx','California':'ca','Montana':'mt','New Mexico':'nm','Arizona':'az','Nevada':'nv','Colorado':'co',
        'Oregon':'or','Wyoming':'wy','Florida':'fl','New York':'ny','Pennsylvania':'pa','Illinois':'il','Ohio':'oh','Georgia':'ga',
        'North Carolina':'nc','Michigan':'mi'}
SPORTS = {  # verified up to July 2026
    'wc':   ('World Cup Winners', 'titles', 'FIFA', [('br','Brazil',5),('de','Germany',4),('it','Italy',4),('ar','Argentina',3),('es','Spain',2)]),
    'euro': ('Euro Champions', 'titles', 'UEFA', [('es','Spain',4),('de','Germany',3),('it','Italy',2),('fr','France',2),('pt','Portugal',1)]),
    'copa': ('Copa America Kings', 'titles', 'CONMEBOL', [('ar','Argentina',16),('uy','Uruguay',15),('br','Brazil',9),('pe','Peru',2),('py','Paraguay',2)]),
}
THEME = {'jobless':'money','inflation':'money','mil':'war','army':'war','gdp':'money','rich':'money','pop':'city','net':'city','area':'nature','life':'nature','tour':'nature'}
FACTS = [  # add only facts you have verified
    ('Cleopatra', 'lived closer in time to the Moon landing than to the building of the Great Pyramid'),
    ('Oxford University', 'was already teaching before the Aztec capital Tenochtitlan was founded'),
    ('Australia', 'is wider from east to west than the Moon’s diameter'),
    ('Maine', 'is the only US state that borders exactly one other state'),
    ('Nintendo', 'was founded in 1889 and started out making playing cards'),
    ('Alaska', 'has more coastline than all other US states combined'),
    ('Russia', 'stretches across 11 time zones'),
    ('Saudi Arabia', 'has no permanent rivers'),
    ('A day on Venus', 'is longer than its year'),
    ('Sharks', 'have been around longer than trees'),
]

# US prices from FRED (official EIA / BLS / Freddie Mac series): key -> (series, title, prefix, suffix)
PRICES = {
    'gas': ('GASREGW', 'US Gas Price', '$', ' /gal'),
    'eggs': ('APU0000708111', 'A Dozen Eggs In The US', '$', ''),
    'milk': ('APU0000709112', 'A Gallon Of Milk In The US', '$', ''),
    'bread': ('APU0000702111', 'A Pound Of Bread In The US', '$', ''),
    'coffee': ('APU0000717311', 'A Pound Of Coffee In The US', '$', ''),
    'mortgage': ('MORTGAGE30US', 'US 30-Year Mortgage Rate', '', '%'),
}

def fred(series):
    text = requests.get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}', timeout=30).text
    rows = []
    for line in text.strip().split('\n')[1:]:
        day, value = line.strip().split(',')[:2]
        try: rows.append((datetime.date.fromisoformat(day), float(value)))
        except ValueError: pass
    return rows

def build_price(name):
    if name == 'gold':
        oz = float(requests.get('https://api.gold-api.com/price/XAU', timeout=30).json()['price'])
        gram = oz / 31.1035
        cols = [(f'{k}K', gram*k/24, f'${gram*k/24:,.0f}') for k in (14, 18, 24)]
        return dict(kind='price', title='Gold Price Per Gram', cols=cols, note=f'One ounce today: ${oz:,.0f}', theme='money', mood='calm',
                    src=f'gold-api.com spot, {datetime.date.today():%b %d, %Y}', yt='How much is gold today? 🥇')
    series, title, pre, suf = PRICES[name]
    data = fred(series)
    day, now = data[-1]
    if (datetime.date.today() - day).days > 100: return None      # never post stale prices
    def ago(years):
        target = day - datetime.timedelta(days=365*years)
        return min(data, key=lambda r: abs((r[0]-target).days))
    points = [ago(5), ago(1), (day, now)]
    cols = [(f'{d:%b %Y}', v, f'{pre}{v:.2f}{suf}') for d, v in points]
    old = points[0][1]
    note = (f'{now-old:+.2f} points in 5 years' if suf == '%' else f'{(now/old-1)*100:+.0f}% in 5 years')
    return dict(kind='price', title=title, cols=cols, note=note, theme='money', mood='calm',
                src=f'FRED {series}, {day:%b %Y}', yt=f'{title}: then vs now 👀')

def topics():
    t = [('rank', g, i) for g in GROUPS for i in IND]
    t += [('states', k) for k in STATES]
    t += [('sport', k) for k in SPORTS]
    year, week, _ = datetime.date.today().isocalendar()
    t += [('price', k, f'{year}-{week}') for k in ('gas', 'gold')]                  # fresh every week
    t += [('price', k, f'{datetime.date.today():%Y-%m}') for k in PRICES if k != 'gas']
    t += [('fact', n) for n in range(len(FACTS))]
    duels = {tuple(sorted(p)) for g in ('Arab','Western','Asian','European') for p in itertools.combinations(GROUPS[g], 2)}
    duels |= {('CN','US'),('RU','US'),('CN','IN'),('SA','TR')}
    duels |= {tuple(sorted(p)) for p in itertools.product(['IN','CN','JP','KR','AU'], GROUPS['Western']+['JP','KR','AU','IN']) if p[0] != p[1]}
    duels |= {tuple(sorted(p)) for p in itertools.product(['SA','AE','EG','QA','MA'], ['US','CA','GB','FR','DE','IN','JP','KR','AU'])}
    t += [('whatif', a, b) for a in 'IN CN EG BR ID SA TR MX'.split() for b in 'US JP KR AU DE CH NO'.split()]
    t += [('battle', a, b) for a, b in sorted(duels)]
    return t

def countries():   # every real country (no regional totals)
    data = requests.get('https://api.worldbank.org/v2/country?format=json&per_page=400', timeout=30).json()[1]
    return {c['iso2Code'] for c in data if c['region']['value'].strip() != 'Aggregates'}

def fetch(codes, ind):
    url = f'https://api.worldbank.org/v2/country/{";".join(codes) if codes else "all"}/indicator/{IND[ind][0]}?format=json&mrnev=1&per_page=400'
    data = requests.get(url, timeout=30).json()[1] or []
    rows = [(r['country']['id'], NAMES.get(r['country']['id'], r['country']['value']), r['value'], int(r['date']))
            for r in data if r['value'] is not None and int(r['date']) >= YEAR - 7]
    return sorted(rows, key=lambda r: -r[2])

def build(t):
    kind = t[0]
    if kind == 'fact':
        who, text = FACTS[t[1]]
        code = {'Cleopatra':'eg','Oxford University':'gb','Australia':'au','Maine':'us-me','Nintendo':'jp','Alaska':'us-ak','Russia':'ru','Saudi Arabia':'sa'}.get(who)
        return dict(kind='fact', title=who, text=text, mood='calm', flags=[code] if code else [], yt=f'Wait… {who}?! 🤯', src='')
    if kind == 'price':
        return build_price(t[1])
    if kind == 'sport':
        title, unit, src, rows = SPORTS[t[1]]
        return dict(kind='bars', title=title, unit=unit, src=src, mood='sport', theme='sport', rows=rows,
                    yt=f'{title}: is YOUR team here? ⚽')
    if kind == 'whatif':
        pair = [t[1], t[2]]
        rich = {r[0]: r for r in fetch(pair, 'rich')}; pop = fetch([t[1]], 'pop'); gdp = fetch([t[1]], 'gdp')
        if len(rich) < 2 or not pop or not gdp: return None
        a, b = rich[t[1]], rich[t[2]]
        return dict(kind='fact', head='WHAT IF?', theme='money', flags=pair, title=f'{a[1]} had {b[1]}’s income?', mood='calm',
                    text=f'With the same GDP per person, its economy would be about {fmt(pop[0][2]*b[2], "$")} instead of {fmt(gdp[0][2], "$")}',
                    src=f'World Bank {"–".join(map(str, sorted({a[3], b[3]})))}, simple estimate', yt=f'What if {a[1]} was as rich as {b[1]}? 🤯')
    if kind == 'states':
        title, unit, src, rows = STATES[t[1]]
        return dict(kind=random.choice(['table','bars']), title=title, unit=unit, src=src, mood='calm', theme='city',
                    rows=[('us-' + ABBR[n], n, v) for n, v in rows], yt=f'{title}: is YOUR state here? 👀')
    if kind == 'battle':
        pair, rounds, years, names = [t[1], t[2]], [], set(), {}
        for ind, label in ROUNDS:
            got = {r[0]: r for r in fetch(pair, ind)}
            if len(got) == 2 and got[pair[0]][2] != got[pair[1]][2]:
                a, b = got[pair[0]], got[pair[1]]
                names = {pair[0]: a[1], pair[1]: b[1]}
                years |= {a[3], b[3]}
                unit = IND[ind][2]
                rounds.append((label, fmt(a[2], unit), fmt(b[2], unit), 0 if a[2] > b[2] else 1))
        if len(rounds) < 3: return None
        rounds = rounds[:len(rounds) - (len(rounds) % 2 == 0)]   # odd number: no ties
        a, b = names[pair[0]], names[pair[1]]
        return dict(kind='battle', title=f'{a} vs {b}', theme='war', codes=pair, names=[a, b], rounds=rounds, mood='war',
                    src=f'World Bank {"–".join(map(str, sorted({min(years), max(years)})))}', yt=f'{a} vs {b}: {len(rounds)} rounds, 1 winner 🔥')
    ind = t[2]
    if t[1] == 'World':
        real = countries(); rows = [r for r in fetch(None, ind) if r[0] in real]
    else:
        rows = fetch(MEMBERS[t[1]], ind)
    if len(rows) < 5: return None
    rows = rows[:10]
    years = sorted({r[3] for r in rows})
    src = f'World Bank {years[0]}' + (f'–{years[-1]}' if len(years) > 1 else '')
    _, title, unit, mood = IND[ind]
    title = f'{title} {WHERE[t[1]]}'
    return dict(kind=random.choice(['table','bars']), theme=THEME[t[2]], title=title, unit=unit, mood='war' if mood == 'war' else 'calm', src=src,
                rows=[r[:3] for r in rows], yt=f'{title} 🔥 Where is your country?')

# ---------- drawing ----------
def font_path():
    if not os.path.exists('Anton.ttf'):
        try:
            r = requests.get('https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf', timeout=30); r.raise_for_status()
            open('Anton.ttf','wb').write(r.content)
        except Exception:
            return '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return 'Anton.ttf'
FP = None
def F(s): return ImageFont.truetype(FP, int(s))

def fit(d, text, size, width):
    while d.textlength(text, font=F(size)) > width and size > 20: size -= 2
    return F(size)

def txt(d, x, y, s, size, fill=INK, width=W-100, anchor='mm', stroke=0):
    d.text((x, y), s, font=fit(d, s, size, width), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=INK)

def fmt(v, unit):
    for n, s in ((1e12,'T'), (1e9,'B'), (1e6,'M'), (1e3,'K')):
        if v >= n: v = f'{v/n:.1f}{s}'; break
    else: v = f'{v:.1f}' if unit in ('%','yrs') else f'{v:.0f}'
    return f'${v}' if unit == '$' else f'{v}{"%" if unit=="%" else " "+unit}'.strip()

FLAGS = {}
def emoji_flag(code):
    if len(code) != 2: return None
    code = code.upper()
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (160, 140))
        ImageDraw.Draw(im).text((10, 10), ''.join(chr(0x1F1E6 + ord(c) - 65) for c in code), font=font, embedded_color=True)
        return im.crop(im.getbbox())
    except Exception: return None

def flag(code, h):
    if not code: return None
    if code not in FLAGS:
        try:
            r = requests.get(f'https://flagcdn.com/w640/{code.lower()}.png', timeout=20); r.raise_for_status()
            FLAGS[code] = Image.open(io.BytesIO(r.content)).convert('RGBA')
        except Exception: FLAGS[code] = emoji_flag(code)
    f = FLAGS[code]
    return f and f.resize((int(f.width*h/f.height), int(h)))

def paste_flag(im, d, code, cx, cy, w, h):
    f = flag(code, h)
    if not f: return False
    if f.width > w: f = f.resize((w, int(f.height*w/f.width)))
    x, y = int(cx-f.width/2), int(cy-f.height/2)
    im.paste(f, (x, y), f)
    return True

def gradient(top, bottom):
    m = Image.linear_gradient('L').resize((W, H))
    return Image.composite(Image.new('RGB', (W, H), bottom), Image.new('RGB', (W, H), top), m)

BASE = {}
def scene(theme):
    if theme in BASE: return BASE[theme].copy()
    top, bot = {'sport':('#CFEAFF','#EAF7E4'), 'money':('#FFF4D6','#DDF2DA'), 'war':('#FFE3BF','#D99A8B'),
                'city':('#DCEBFF','#FFF0E4'), 'nature':('#CFE3FA','#FFE9DA')}[theme]
    im = gradient(top, bot); d = ImageDraw.Draw(im); r = random.Random(theme)
    if theme == 'sport':
        for i in range(7): d.rectangle([0, 1250+i*100, W, 1350+i*100], fill=['#8FD07F','#7CC56C'][i%2])
        d.ellipse([240, 1500, 840, 1800], outline='white', width=10); d.line([0, 1650, W, 1650], fill='white', width=10)
        for _ in range(900):
            x, y = r.randrange(W), r.randrange(1120, 1250); d.ellipse([x, y, x+14, y+14], fill=r.choice(C))
        for x in (60, 1020):
            d.line([x, 200, x, 1150], fill='#7A8AA8', width=12); d.rounded_rectangle([x-55, 150, x+55, 230], 12, fill='#FFFBE0', outline='#7A8AA8', width=6)
    elif theme == 'money':
        for i in range(12):
            h = 60+i*38; d.rounded_rectangle([20+i*90, 1900-h, 85+i*90, 1920], 14, fill='#B9E3B0')
        d.line([(20+i*90+32, 1780-i*40-r.randrange(50)) for i in range(12)], fill='#4DAE6A', width=14, joint='curve')
    elif theme == 'war':
        d.ellipse([340, 1350, 740, 1750], fill='#FFC27A')
        for base, col, h in ((1750, '#A9788A', 300), (1920, '#6F5470', 260)):
            d.polygon([(0, H)] + [(x, base-r.randrange(h)) for x in range(0, W+1, 135)] + [(W, H)], fill=col)
    elif theme == 'city':
        for x in range(0, W, 120):
            h = r.randrange(220, 620); d.rectangle([x+8, H-h, x+112, H], fill=r.choice(['#B7C6F2','#C9B8F0','#A9D3EC']))
            for y in range(H-h+30, H-20, 55):
                for dx in (30, 72): d.rectangle([x+dx, y, x+dx+18, y+25], fill='#FFF2B8')
    else:
        for base, col in ((1620, '#E8F0FB'), (1780, '#FFFFFF')):
            d.polygon([(0, H)] + [(x, base+int(70*math.sin(x/170+base))) for x in range(0, W+1, 40)] + [(W, H)], fill=col)
    BASE[theme] = im
    return im.copy()

def background(theme, t):
    im = scene(theme); d = ImageDraw.Draw(im); r = random.Random(7)
    if theme in ('nature', 'city'):      # gentle snow
        for _ in range(90):
            x, y, z = r.randrange(W), r.randrange(H), r.randrange(3, 10)
            x += 25*math.sin(t+y); y = (y+t*(30+z*12)) % H; d.ellipse([x, y, x+z, y+z], fill='white')
    elif theme == 'money':              # floating coins
        for _ in range(14):
            x, y, z = r.choice([r.randrange(0, 140), r.randrange(940, 1040)]), r.randrange(H), r.randrange(30, 55)
            y = (y-t*80) % H; d.ellipse([x-z, y-z, x+z, y+z], fill=GOLD, outline='#C99700', width=6)
            d.text((x, y), '$', font=F(z*1.3), fill='#8A6500', anchor='mm')
    elif theme == 'war':                # radar pulse
        for k in range(4):
            q = (t*.35+k/4) % 1; z = int(100+900*q); d.ellipse([540-z, 700-z, 540+z, 700+z], outline='#F2B597', width=5)
    else:                               # stadium confetti
        for _ in range(60):
            x, y = r.randrange(W), (r.randrange(H)+t*140) % H; d.rectangle([x, y, x+12, y+20], fill=r.choice(C))
    f = F(120); x = W/2 - d.textlength('RANKED', font=f)/2
    for i, (ch, col) in enumerate(zip('RANKED', C)):
        y = 215 - i*9 + math.sin(t*4+i)*3
        d.text((x+7, y+7), ch, font=f, fill=INK, anchor='ls')
        d.text((x, y), ch, font=f, fill=col, anchor='ls', stroke_width=3, stroke_fill=INK)
        x += d.textlength(ch, font=f) + 7
    return im, d

def box(d, xy, fill, r=28):
    x0,y0,x1,y1 = xy
    d.rounded_rectangle([x0+9,y0+9,x1+9,y1+9], r, fill=INK)
    d.rounded_rectangle(xy, r, fill=fill, outline=INK, width=5)

def ease(x): x = min(max(x,0),1); return 1-(1-x)**3

def frame(p, t):
    im, d = background(p.get('theme', 'nature'), t)
    kind = p['kind']; hide = t < SEC-2.2
    if kind == 'fact':
        box(d, (70, 330, 1010, 1360), 'white', 50)
        txt(d, W/2, 420, p.get('head', 'DID YOU KNOW?'), 80, C[0])
        y = 520
        if p.get('flags'):
            for i, c in enumerate(p['flags']): paste_flag(im, d, c, 540 if len(p['flags']) == 1 else 330+i*420, 580, 300, 180)
            y = 730
        txt(d, W/2, y, p['title'], 92, width=860)
        lines, line = [], ''
        for w in p['text'].split():
            if d.textlength(line+' '+w, font=F(68)) > 800: lines.append(line); line = w
            else: line = (line+' '+w).strip()
        lines.append(line)
        for i, l in enumerate(lines[:int(len(lines)*ease((t-.2)/2) + .999)]): txt(d, W/2, y+140+i*96, l, 68, width=840)
        foot = 'WHAT DO YOU THINK?'
    elif kind == 'battle':
        n = len(p['rounds']); score = [0, 0]
        for i, cx in enumerate((285, 795)):
            box(d, (cx-235, 265, cx+235, 540), [C[4], C[0]][i], 40)
            paste_flag(im, d, p['codes'][i], cx, 355, 280, 140)
            txt(d, cx, 480, p['names'][i].upper(), 72, 'white', 440, stroke=3)
        d.ellipse([470, 335, 610, 475], fill=GOLD, outline=INK, width=8); txt(d, 540, 405, 'VS', 76)
        for k, (label, va, vb, win) in enumerate(p['rounds']):
            y = 570 + k*140; done = t >= .3 + k*(3.5/n)
            box(d, (50, y, 1030, y+122), 'white', 26); txt(d, 540, y+28, label, 42, C[5], 600)
            if done: score[win] += 1
            for i, (cx, v) in enumerate(((285, va), (795, vb))):
                if done and i == win: d.rounded_rectangle([cx-215, y+52, cx+215, y+114], 28, fill=GOLD, outline=INK, width=4)
                txt(d, cx, y+82, v if done else '?', 52, width=400)
        box(d, (320, 1285, 760, 1390), INK, 40); txt(d, 540, 1337, f'{score[0]}  -  {score[1]}', 76, 'white')
        if not hide:
            w = 0 if score[0] > score[1] else 1
            txt(d, [180, 900][w], 1337, 'WIN!', 70, [C[4], C[0]][w], stroke=4)
        foot = 'WHO WINS?' if hide else 'FAIR? COMMENT!'
    elif kind == 'price':
        box(d, (50, 265, 1030, 420), INK); txt(d, W/2, 342, p['title'].upper(), 84, 'white', 920)
        top = max(c[1] for c in p['cols'])
        for i, (label, v, shown) in enumerate(p['cols']):
            cx = 210 + i*330; y = 1150 - int((120+480*v/top)*ease((t-i*.35)/.7)); secret = hide and i == 2
            box(d, (cx-125, y, cx+125, 1150), [C[4], C[5], GOLD][i], 24)
            txt(d, cx, y-55, '???' if secret else shown, 66, width=300)
            box(d, (cx-135, 1175, cx+135, 1260), 'white', 20); txt(d, cx, 1217, label.upper(), 46, width=250)
        box(d, (60, 1315, 1020, 1400), 'white', 30); txt(d, W/2, 1357, 'GUESS THE LAST ONE' if hide else p['note'], 50, width=900)
        foot = 'YOUR GUESS?' if hide else 'IS IT TOO HIGH?'
    else:
        box(d, (50, 265, 1030, 420), INK); txt(d, W/2, 342, p['title'].upper(), 84, 'white', 920)
        rows = p['rows']; top = max(r[2] for r in rows)
        show = lambda v: f'{v} title' + ('' if v == 1 else 's') if p['unit'] == 'titles' else fmt(v, p['unit'])
        if kind == 'bars':               # columns with flags
            for i, (code, name, v) in enumerate(rows[:5]):
                cx = 156 + i*192; h = int((90+430*v/top)*ease((t-(4-i)*.2)/.6)); y = 1160-h
                secret = hide and i == 0
                box(d, (cx-80, y, cx+80, 1160), GOLD if i == 0 else C[(i+2) % 6], 20)
                txt(d, cx, y+45, str(i+1), 56)
                if not secret: paste_flag(im, d, code, cx, y-60, 150, 90)
                txt(d, cx, y-140, '???' if secret else show(v), 48, width=180)
                box(d, (cx-88, 1180, cx+88, 1255), 'white', 18); txt(d, cx, 1217, '?????' if secret else name, 40, width=160)
        else:
            gap = min(100, 880//len(rows)); has = any(r[0] for r in rows)
            for i, (code, name, v) in enumerate(rows):
                y = 450 + i*gap; a = ease((t-(len(rows)-1-i)*.18)/.4)
                if a <= 0: continue
                x = int((1-a)*1100); secret = hide and i == 0; cy = y+(gap-18)/2
                box(d, (60+x, y, 1020+x, y+gap-18), GOLD if i == 0 else 'white', 20)
                txt(d, 118+x, cy, str(i+1), 52); nx = 180+x
                if has:
                    if not secret: paste_flag(im, d, code, 228+x, cy, 96, gap-40)
                    nx = 300+x
                txt(d, nx, cy, '??????' if secret else name, 50, width=370, anchor='lm')
                txt(d, 990+x, cy, '???' if secret else show(v), 46, width=250, anchor='rm')
        # one line that explains the ranking
        a, b = rows[0], rows[1]
        note = 'WHO TAKES FIRST PLACE?' if hide else (f'{a[1]} leads {b[1]} by {show(a[2]-b[2])}' if a[2] != b[2] else f'{a[1]} and {b[1]} are tied')
        box(d, (60, 1315, 1020, 1400), 'white', 30); txt(d, W/2, 1357, note, 50, width=900)
        foot = 'WHO IS #1?' if hide else 'AGREE? COMMENT!'
    box(d, (190, 1430, 890, 1520), C[5], 45); txt(d, W/2, 1475, foot, 56, 'white', 640)
    if p['src']: txt(d, W/2, 1565, 'Source: ' + p['src'], 34)
    d.rectangle([0, H-18, int(W*t/SEC), H], fill=C[0])
    return im

# ---------- music (generated, or your own files in music/) ----------
def make_music(mood, path):
    n = SR*SEC; out = np.zeros(n); rng = np.random.default_rng(); x = np.arange(n)/SR
    def add(at, sig):
        at = int(at*SR)
        if at < n: out[at:at+len(sig)] += sig[:n-at]
    def soft(k): return np.convolve(rng.uniform(-1, 1, n), np.ones(k)/k, 'same')
    root = random.choice([98, 110, 123.5, 130.8])
    if mood == 'war':                    # epic drums + low brass
        def drum(vol):
            u = np.arange(int(SR*.6))/SR
            return vol*np.sin(2*np.pi*(55*u+4*(1-np.exp(-u*20))))*np.exp(-u*6)
        for bar in (0, 2, 4):
            for off, v in ((0, 1), (.5, .5), (.75, .5), (1, .9), (1.5, .7)): add(bar+off, drum(v))
        for h, v in ((1, .16), (1.5, .12), (2, .08), (3, .05)):
            out += v*np.sin(2*np.pi*root*h*x)*np.minimum(1, x/2)
    else:                                # calm: wind + warm pad + chimes
        wind = soft(90); out += wind/np.abs(wind).max()*(.16+.1*np.sin(x*1.3))
        for h in (1, 1.25, 1.5, 2):
            out += .07*np.sin(2*np.pi*root*2*h*x)*np.minimum(1, x/1.5)
        for k in range(5):
            u = np.arange(int(SR*1.6))/SR
            add(.3+k*1.1, .12*np.sin(2*np.pi*root*4*random.choice([1, 1.25, 1.5, 2])*u)*np.exp(-u*3)*np.minimum(1, u*60))
        if mood == 'sport':              # crowd and a light beat
            crowd = soft(12); out += crowd/np.abs(crowd).max()*.12*np.minimum(1, x/4)
            u = np.arange(int(SR*.3))/SR
            for k in range(12): add(k*.5, .45*np.sin(2*np.pi*70*u)*np.exp(-u*14))
    fade = np.minimum(1, np.minimum(x/.3, (SEC-x)/.6))
    out = (out*fade/max(1e-9, np.abs(out).max())*.6*32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())

def render(p, out='video.mp4'):
    global FP
    FP = FP or font_path()
    own = glob.glob(f'music/{p["mood"]}*.mp3') + glob.glob(f'music/{p["mood"]}*.wav')
    if own: audio = random.choice(own)
    else: audio = 'music.wav'; make_music(p['mood'], audio)
    ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-stream_loop','-1','-i',audio,'-t',str(SEC),'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac',out], stdin=subprocess.PIPE)
    for i in range(FPS*SEC): ff.stdin.write(frame(p, i/FPS).tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg failed')

NATIVE = {'US':'America','GB':'Britain','SA':'السعودية','AE':'الإمارات','EG':'مصر','QA':'قطر','KW':'الكويت','OM':'عمان','BH':'البحرين',
    'IQ':'العراق','JO':'الأردن','MA':'المغرب','DZ':'الجزائر','TN':'تونس','LB':'لبنان','LY':'ليبيا','IN':'भारत','JP':'日本','KR':'한국','CN':'中国',
    'BR':'Brasil','DE':'Deutschland','FR':'LaFrance','IT':'Italia','ES':'España','MX':'México','TR':'Türkiye','PK':'پاکستان','BD':'বাংলাদেশ',
    'TH':'ประเทศไทย','PH':'Pilipinas','RU':'Россия','PL':'Polska','NL':'Nederland','SE':'Sverige','NO':'Norge','CH':'Schweiz','GR':'Ελλάδα','UA':'Україна'}
TOPIC_TAGS = {'money':['Economy','Money'], 'war':['Military','Army'], 'sport':['Football','Soccer'],
              'city':['Geography','Population'], 'nature':['Geography','Travel'], 'mystery':['DidYouKnow','Facts']}
PRICE_TAGS = ['CostOfLiving','Prices','Inflation','USA','America','Money']

def hashtags(p):
    names = {}
    for code, name, *_ in p.get('rows', [])[:5]: names[code] = name
    for code, name in zip(p.get('codes', []), p.get('names', [])): names[code] = name
    for code in p.get('flags', []): names.setdefault(code, {'us-me':'Maine','us-ak':'Alaska'}.get(code) or NAMES.get(code.upper()))
    country = []
    for code, name in names.items():
        if name: country.append(name)
        if code and code.upper() in NATIVE: country.append(NATIVE[code.upper()])
    topic = TOPIC_TAGS.get(p.get('theme'), ['Facts'])
    if p.get('head'): topic = ['WhatIf'] + topic
    if p['kind'] == 'price': topic = (['Gold','GoldPrice','Money','Investing'] if 'Gold' in p['title'] else PRICE_TAGS)
    clean = [''.join(w.split()).replace('’', '').replace('.', '') for w in ['Shorts'] + country[:9] + topic + ['Viral','Ranking','Ranked']]
    return list(dict.fromkeys(clean))[:15]

def upload(p):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as api
    from googleapiclient.http import MediaFileUpload
    cr = Credentials(None, refresh_token=os.environ['YT_REFRESH_TOKEN'], client_id=os.environ['YT_CLIENT_ID'],
                     client_secret=os.environ['YT_CLIENT_SECRET'], token_uri='https://oauth2.googleapis.com/token')
    tags = hashtags(p)
    desc = f'{p["yt"]}\nDid #1 surprise you? Tell us your country in the comments 👇\n\nSource: {p["src"] or "Ranked facts"}\n\n' + ' '.join('#' + t for t in tags)
    body = dict(snippet=dict(title=p['yt'][:90]+' #Shorts', description=desc, categoryId='27', tags=tags),
                status=dict(privacyStatus='public', selfDeclaredMadeForKids=False))
    r = api('youtube','v3',credentials=cr).videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload('video.mp4')).execute()
    print('uploaded', r['id'])

# ---------- daily trends (Google Trends RSS) ----------
# only matches a country we have real data for; never writes claims about the news itself
ALIASES = {'CN':['china'],'JP':['japan'],'IN':['india'],'BR':['brazil'],'MX':['mexico'],'CA':['canada'],'GB':['england','britain','uk'],
    'FR':['france'],'DE':['germany'],'IT':['italy'],'ES':['spain'],'AU':['australia'],'KR':['south korea','korea'],'RU':['russia'],
    'SA':['saudi'],'AE':['uae','dubai'],'EG':['egypt'],'QA':['qatar'],'MA':['morocco'],'NO':['norway'],'SE':['sweden'],'CH':['switzerland'],
    'NL':['netherlands'],'PL':['poland'],'PT':['portugal'],'GR':['greece'],'UA':['ukraine'],'ID':['indonesia'],'PK':['pakistan'],'PH':['philippines']}
SENSITIVE = r'\b(dead|dies|died|death|killed?|quake|earthquake|crash|attack|shooting|war|bomb\w*|explosion|missile|hostage|flood\w*|fire|storm|hurricane|disaster|crisis|protest\w*|arrest\w*)\b'

def trend_codes():
    found = []
    for geo in ('US','GB','CA','AU'):
        try: root = ET.fromstring(requests.get(f'https://trends.google.com/trending/rss?geo={geo}', timeout=20).content)
        except Exception as e: print('trends', geo, e); continue
        for item in root.iter('item'):
            title = (item.findtext('title') or '').lower()
            context = ' '.join((el.text or '') for el in item.iter()).lower()
            print('trend', geo, title)
            if re.search(SENSITIVE, context): continue
            found += [c for c, words in ALIASES.items() if any(re.search(rf'\b{w}\b', title) for w in words)]
    return list(dict.fromkeys(found))

def trend_video(pool, hist, today):
    if any(h.get('trend') and h['date'] == str(today) for h in hist): return None   # one a day
    codes = trend_codes()
    if not codes: return None
    duels = [t for t in pool if t[0] == 'battle' and codes[0] in t[1:]]
    both = [('battle', *sorted(codes[:2]))] if len(codes) > 1 else []   # two countries trending together
    for t in both + duels[:5]:
        try: p = build(t)
        except Exception as e: print('skip', t, e); continue
        if p:
            p['yt'] = '🔥 Trending: ' + p['yt']
            return t, p
    return None

if __name__ == '__main__':
    hist = json.load(open('history.json')) if os.path.exists('history.json') else []
    today = datetime.date.today()
    used = {h['key'] for h in hist if (today - datetime.date.fromisoformat(h['date'])).days < 365}   # fresh data next year
    pool = [t for t in topics() if '|'.join(map(str,t)) not in used]
    random.shuffle(pool)
    if not pool:   # everything used this year: start again from the oldest
        latest = {h['key']: h['date'] for h in hist}
        oldest = sorted((t for t in topics() if '|'.join(map(str,t)) in latest), key=lambda t: latest['|'.join(map(str,t))])
        pool = oldest[:20]
    last = hist[-1]['type'] if hist else ''
    want = random.choice([x for x in ('rank','battle','fact','states','whatif','sport','price') if x != last])
    pool.sort(key=lambda t: t[0] != want)      # never the same type twice in a row
    hot = trend_video(pool, hist, today)
    if hot: t, p = hot
    else:
        for t in pool:
            try: p = build(t)
            except Exception as e: print('skip', t, e); continue
            if p: break
        else: raise SystemExit('No new topics left: add more content')
    print(p['yt']); render(p)
    if os.getenv('UPLOAD') == 'true':
        upload(p)
        hist.append(dict(key='|'.join(map(str,t)), type=t[0], date=str(today), trend=bool(hot)))
        json.dump(hist, open('history.json','w'), indent=1)
