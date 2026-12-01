import sys, re, json, collections
sys.path.insert(0, 'scripts'); import add_transcript as a; from transfer_speakers import transfer
EV = 'youthconnekt-africa-2026-8pcb6efi'; D = f'data/{EV}/transcripts/'
FIX = [(r'Youth ?Conn?ec?k?t\b', 'YouthConnekt'), (r'YouthConnekts', 'YouthConnekt')]
OV = json.load(open('/home/claude/yca/dec1/overrides.json')) if len(sys.argv) > 1 else {}
def newsegs(f):
    S = a.parse([p for p in a.read_docx(f'/home/claude/yca/dec1/{f}.docx') if p.strip()])
    for x in S:
        for p, r in FIX: x['text'] = re.sub(p, r, x['text'])
    return S
def old(sid, tag=False):
    t = json.load(open(D + sid + '.json')); segs = [dict(x) for p in t['parts'] for x in p['segments']]
    if tag:
        for x in segs: x['_tag'] = sid + '|' + x['speaker']
    return t, segs
def write(sid, segs, note):
    tr = {'language': 'en', 'languageLabel': a.LANGS['en'], 'parts': [{'title': '', 'segments': segs}]}
    if note: tr['speakerNote'] = note
    a.save('.', EV, sid, tr)
def report(sid, segs):
    w = collections.Counter(); 
    for s in segs: w[bool(s['speaker'])] += len(s['text'].split())
    print(f'  {sid}: {len(segs)} segs, labelled {w[True]*100//max(1,sum(w.values()))}% of {sum(w.values())} words')
results = {}
for f, sid in [('sport', 'd3-02'), ('d2-10', 'd2-10'), ('d2-02', 'd2-02'), ('d2-04', 'd2-04'), ('d1-03', 'd1-03')]:
    t, o = old(sid); results[sid] = (transfer(newsegs(f), o, OV.get(sid, [])), t.get('speakerNote'))
# opening covers D1-01 + D1-02
t1, o1 = old('d1-01', True); t2, o2 = old('d1-02', True)
o1[0]['_tag'] = None  # tail of the Minister's speech was left open; let the new full text decide
segs = transfer(newsegs('opening'), o1 + o2, [(a_, 'd1-01|' + w) for a_, w in OV.get('d1-01', [])] + [(a_, 'd1-02|' + w) for a_, w in OV.get('d1-02', [])])
first2 = next(i for i, s in enumerate(segs) if s['speaker'].startswith('d1-02|') and len(s['text'].split()) > 8)
split = lambda xs: [dict(x, speaker=x['speaker'].split('|', 1)[1] if '|' in x['speaker'] else '') for x in xs]
results['d1-01'] = (split(segs[:first2]), t1.get('speakerNote')); results['d1-02'] = (split(segs[first2:]), t2.get('speakerNote'))
print('D1-02 starts with:', segs[first2]['text'][:120])
for sid, (s, note) in results.items():
    report(sid, s)
    json.dump(s, open(f'/home/claude/yca/dec1/{sid}.out.json', 'w'), ensure_ascii=False)
if '--write' in sys.argv:
    for sid, (s, note) in results.items(): write(sid, s, note)
