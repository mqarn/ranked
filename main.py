import os, io, json, math, random, wave, subprocess, datetime, itertools, glob
import numpy as np, requests
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SEC, SR = 1080, 1920, 30, 7, 44100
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
# indicator: (World Bank code, title, unit, mood)
IND = {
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

def topics():
    t = [('rank', g, i) for g in GROUPS for i in IND]
    t += [('states', k) for k in STATES]
    t += [('fact', n) for n in range(len(FACTS))]
    duels = {tuple(sorted(p)) for g in ('Arab','Western','Asian','European') for p in itertools.combinations(GROUPS[g], 2)}
    duels |= {('CN','US'),('RU','US'),('CN','IN'),('SA','TR')}
    duels |= {tuple(sorted(p)) for p in itertools.product(['IN','CN','JP','KR','AU'], GROUPS['Western']+['JP','KR','AU','IN']) if p[0] != p[1]}
    duels |= {tuple(sorted(p)) for p in itertools.product(['SA','AE','EG','QA','MA'], ['US','CA','GB','FR','DE','IN','JP','KR','AU'])}
    t += [('whatif', a, b) for a in 'IN CN EG BR ID SA TR MX'.split() for b in 'US JP KR AU DE CH NO'.split()]
    t += [('battle', a, b) for a, b in sorted(duels)]
    return t

def fetch(codes, ind):
    url = f'https://api.worldbank.org/v2/country/{";".join(codes)}/indicator/{IND[ind][0]}?format=json&mrnev=1&per_page=200'
    data = requests.get(url, timeout=30).json()[1] or []
    rows = [(r['country']['id'], NAMES.get(r['country']['id'], r['country']['value']), r['value'], int(r['date']))
            for r in data if r['value'] is not None and int(r['date']) >= YEAR - 7]
    return sorted(rows, key=lambda r: -r[2])

def build(t):
    kind = t[0]
    if kind == 'fact':
        who, text = FACTS[t[1]]
        return dict(kind='fact', title=who, text=text, mood='mystery', yt=f'Wait… {who}?! 🤯', src='')
    if kind == 'whatif':
        pair = [t[1], t[2]]
        rich = {r[0]: r for r in fetch(pair, 'rich')}; pop = fetch([t[1]], 'pop'); gdp = fetch([t[1]], 'gdp')
        if len(rich) < 2 or not pop or not gdp: return None
        a, b = rich[t[1]], rich[t[2]]
        return dict(kind='fact', head='WHAT IF?', title=f'{a[1]} had {b[1]}’s income?', mood='mystery',
                    text=f'With the same GDP per person, its economy would be about {fmt(pop[0][2]*b[2], "$")} instead of {fmt(gdp[0][2], "$")}',
                    src=f'World Bank {min(a[3], b[3])}–{max(a[3], b[3])}, simple estimate', yt=f'What if {a[1]} was as rich as {b[1]}? 🤯')
    if kind == 'states':
        title, unit, src, rows = STATES[t[1]]
        return dict(kind=random.choice(['table','bars']), title=title, unit=unit, src=src, mood='hype',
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
        return dict(kind='battle', title=f'{a} vs {b}', codes=pair, names=[a, b], rounds=rounds, mood='war',
                    src=f'World Bank {min(years)}–{max(years)}', yt=f'{a} vs {b}: {len(rounds)} rounds, 1 winner 🔥')
    codes, ind = GROUPS[t[1]], t[2]
    rows = fetch(codes, ind)
    if len(rows) < 5: return None
    rows = rows[:10]
    years = sorted({r[3] for r in rows})
    src = f'World Bank {years[0]}' + (f'–{years[-1]}' if len(years) > 1 else '')
    _, title, unit, mood = IND[ind]
    title = f'{title}: {t[1]}'
    return dict(kind=random.choice(['table','bars']), title=title, unit=unit, mood=mood, src=src,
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

def background(t):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    for a in range(0, 360, 20):
        d.polygon([(W/2,H/2)] + [(W/2+2000*math.cos(math.radians(b+t*8)), H/2+2000*math.sin(math.radians(b+t*8))) for b in (a, a+10)], fill=RAY)
    f = F(120); x = W/2 - d.textlength('RANKED', font=f)/2
    for i, (ch, col) in enumerate(zip('RANKED', C)):   # brand: rising letters
        y = 215 - i*9 + math.sin(t*6+i)*4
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
    im, d = background(t)
    kind = p['kind']
    if kind == 'fact':
        box(d, (70, 420, 1010, 1420), 'white', 50)
        txt(d, W/2, 520, p.get('head', 'DID YOU KNOW?'), 80, C[0])
        txt(d, W/2, 670, p['title'], 120, width=840)
        lines, line = [], ''
        for w in p['text'].split():
            if d.textlength(line+' '+w, font=F(76)) > 800: lines.append(line); line = w
            else: line = (line+' '+w).strip()
        lines.append(line)
        shown = int(len(lines)*ease((t-.3)/2.5) + .999)
        for i, l in enumerate(lines[:shown]): txt(d, W/2, 850+i*110, l, 76, width=840)
        foot = 'WHAT DO YOU THINK?' if p.get('head') else 'DID YOU KNOW THIS?'
    elif kind == 'battle':
        a, b = p['names']; n = len(p['rounds']); score = [0, 0]
        for i, cx in enumerate((285, 795)):
            box(d, (cx-235, 275, cx+235, 625), [C[4], C[0]][i], 40)
            paste_flag(im, d, p['codes'][i], cx, 385, 300, 170)
            txt(d, cx, 525, p['names'][i].upper(), 76, 'white', 440, stroke=3)
        d.ellipse([465,380,615,530], fill=GOLD, outline=INK, width=8); txt(d, 540, 455, 'VS', 82)
        for k, (label, va, vb, win) in enumerate(p['rounds']):
            y = 660 + k*165; start = .4 + k*(4.3/n)
            box(d, (50, y, 1030, y+145), 'white', 26)
            txt(d, 540, y+32, label, 46, C[5], 600)
            done = t >= start
            if done: score[win] += 1
            for i, (cx, v) in enumerate(((285, va), (795, vb))):
                if done and i == win: d.rounded_rectangle([cx-215, y+62, cx+215, y+134], 30, fill=GOLD, outline=INK, width=4)
                txt(d, cx, y+98, v if done else '?', 58, width=400)
        hide = t < SEC-1.8
        box(d, (290, 1500, 790, 1620), INK, 40)
        txt(d, 540, 1560, f'{score[0]}  -  {score[1]}', 84, 'white')
        if not hide:
            w = 0 if score[0] > score[1] else 1
            txt(d, 165, 1560, 'WIN!' if w == 0 else '', 70, C[4]); txt(d, 915, 1560, 'WIN!' if w else '', 70, C[0])
        foot = 'WHO WINS?' if hide else 'FAIR? COMMENT!'
    else:
        box(d, (50, 280, 1030, 440), INK); txt(d, W/2, 360, p['title'].upper(), 88, 'white', 920)
        rows = p['rows']; top = max(r[2] for r in rows)
        hide = t < SEC-2.5          # suspense: #1 is revealed late
        gap = min(125, 1150//len(rows)); has = any(r[0] for r in rows)
        for i, (code, name, v) in enumerate(rows):
            y = 490 + i*gap
            a = ease((t - (len(rows)-1-i)*.22)/.4)   # rows enter from last to first
            if a <= 0: continue
            x = int((1-a)*1100); secret = hide and i == 0
            if p['kind'] == 'table': box(d, (60+x, y, 1020+x, y+gap-20), GOLD if i == 0 else 'white', 22)
            else: box(d, (60+x, y, 60+x+int(580+180*(v/top)), y+gap-20), GOLD if i == 0 else C[i % 6], 22)
            cy = y + (gap-20)/2
            txt(d, 120+x, cy, str(i+1), 58)
            nx = 180+x
            if has:
                if not secret: paste_flag(im, d, code, 230+x, cy, 100, gap-48)
                nx = 305+x
            txt(d, nx, cy, '??????' if secret else name, 56, width=360 if has else 430, anchor='lm')
            val = '???' if secret else fmt(v, p['unit'])
            if p['kind'] == 'table': txt(d, 990+x, cy, val, 52, width=260, anchor='rm')
            else: txt(d, 1010+x, cy, val, 44, width=170, anchor='rm')
        foot = 'WHO IS #1?' if hide else 'AGREE? COMMENT!'
    pulse = 1 + .04*math.sin(t*9)
    box(d, (int(540-380*pulse), 1660, int(540+380*pulse), 1765), C[5], 50); txt(d, W/2, 1710, foot, 62, 'white', 700)
    if p['src']: txt(d, W/2, 1810, 'Source: ' + p['src'], 34)
    d.rectangle([0, H-18, int(W*t/SEC), H], fill=C[0])
    return im

# ---------- music (generated, or your own files in music/) ----------
def make_music(mood, path):
    bpm = random.randint(*{'war':(80,100),'hype':(118,140),'chill':(85,100),'mystery':(70,90)}[mood])
    n = SR*SEC; out = np.zeros(n); beat = int(SR*60/bpm); rng = np.random.default_rng()
    def add(at, sig):
        if at < n: out[at:at+len(sig)] += sig[:n-at]
    def tone(freq, dur, vol, decay):
        x = np.arange(int(SR*dur))/SR
        return vol*np.sin(2*np.pi*freq*x)*np.exp(-x*decay)
    def noise(dur, vol, decay):
        x = np.arange(int(SR*dur))/SR
        return vol*rng.uniform(-1,1,len(x))*np.exp(-x*decay)
    root = random.choice([110, 123.5, 130.8, 146.8])
    scale = [0,3,5,7,10,12] if mood in ('war','mystery') else [0,4,7,9,12,16]
    for k in range(n//(beat//2)+1):
        at = k*beat//2
        if mood == 'war':
            add(at, noise(.12, .18 if k%2 else .3, 30))
            if k%4 == 0: add(at, tone(55, .7, .8, 5))
        elif mood == 'hype':
            if k%2 == 0: add(at, tone(60, .25, .8, 14))
            add(at, noise(.04, .12, 80))
            if k%4 == 2: add(at, noise(.15, .3, 25))
        if mood != 'war' or k%2 == 0:
            f = root*2*2**(random.choice(scale)/12)
            add(at, tone(f, .5, .22, 6 if mood != 'mystery' else 3))
        if k%8 == 0: add(at, tone(root/2, beat*3/SR, .3, 1))
    fade = np.minimum(1, (n-np.arange(n))/(SR*.5))
    out = (out*fade/max(1e-9, np.abs(out).max())*.8*32767).astype(np.int16)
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

def upload(p):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as api
    from googleapiclient.http import MediaFileUpload
    cr = Credentials(None, refresh_token=os.environ['YT_REFRESH_TOKEN'], client_id=os.environ['YT_CLIENT_ID'],
                     client_secret=os.environ['YT_CLIENT_SECRET'], token_uri='https://oauth2.googleapis.com/token')
    desc = f'{p["title"]}\nSource: {p["src"] or "Ranked facts"}\nWhere do you stand? Comment below.\n#Shorts #Ranked'
    body = dict(snippet=dict(title=p['yt'][:90]+' #Shorts', description=desc, categoryId='27'),
                status=dict(privacyStatus='public', selfDeclaredMadeForKids=False))
    r = api('youtube','v3',credentials=cr).videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload('video.mp4')).execute()
    print('uploaded', r['id'])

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
    want = random.choice([x for x in ('rank','battle','fact','states','whatif') if x != last])
    pool.sort(key=lambda t: t[0] != want)      # never the same type twice in a row
    for t in pool:
        try: p = build(t)
        except Exception as e: print('skip', t, e); continue
        if p: break
    else: raise SystemExit('No new topics left: add more content')
    print(p['yt']); render(p)
    if os.getenv('UPLOAD') == 'true':
        upload(p)
        hist.append(dict(key='|'.join(map(str,t)), type=t[0], date=str(today)))
        json.dump(hist, open('history.json','w'), indent=1)
