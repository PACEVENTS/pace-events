import sys, re, json, collections
sys.path.insert(0, 'scripts'); import add_transcript as a; from transfer_speakers import transfer
EV = 'youthconnekt-africa-2026-8pcb6efi'; D = f'data/{EV}/transcripts/'
FIX = [(r'Youth ?Conn?ec?k?t\b', 'YouthConnekt'), (r'YouthConnekts', 'YouthConnekt')]
def newsegs(f):
    S = a.parse([p for p in a.read_docx(f'/home/claude/yca/dec2/{f}.docx') if p.strip()])
    for x in S:
        for p, r in FIX: x['text'] = re.sub(p, r, x['text'])
    return S
def cov(segs):
    w = collections.Counter()
    for s in segs: w[bool(s['speaker'])] += len(s['text'].split())
    return w[True] * 100 // max(1, sum(w.values()))
for sid in ['d1-03', 'd3-03', 'd3-02', 'd3-04', 'd2-14', 'd1-05']:
    t = json.load(open(D + sid + '.json')); old = [x for p in t['parts'] for x in p['segments']]
    new = transfer(newsegs(sid), old)
    print(f'{sid}: old labelled {cov(old)}% -> new {cov(new)}%, note={bool(t.get("speakerNote"))}')
    if '--write' in sys.argv:
        tr = {'language': 'en', 'languageLabel': a.LANGS['en'], 'parts': [{'title': '', 'segments': new}]}
        if t.get('speakerNote'): tr['speakerNote'] = t['speakerNote']
        a.save('.', EV, sid, tr)
if '--write' in sys.argv:
    tr = {'language': 'en', 'languageLabel': a.LANGS['en'], 'parts': [
        {'title': 'SafeTag Africa Hack Lab 2026: pitch finale', 'segments': newsegs('safetag')},
        {'title': 'Meta: building your presence and staying safe online', 'segments': newsegs('meta')}]}
    a.save('.', EV, 'd2-09', tr)
