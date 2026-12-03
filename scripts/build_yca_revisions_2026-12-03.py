import sys, re, json, collections
sys.path.insert(0, 'scripts'); import add_transcript as a; from transfer_speakers import transfer
EV = 'youthconnekt-africa-2026-8pcb6efi'; D = f'data/{EV}/transcripts/'; SRC = '/home/claude/yca/dec3/'
FIX = [(r'Youth ?Conn?ec?k?t\b', 'YouthConnekt'), (r'YouthConnekts', 'YouthConnekt')]
def newsegs(f):
    S = a.parse([p for p in a.read_docx(SRC + f + '.docx') if p.strip()])
    for x in S:
        for p, r in FIX: x['text'] = re.sub(p, r, x['text'])
    return S
def oldsegs(sid): t = json.load(open(D + sid + '.json')); return t, [x for p in t['parts'] for x in p['segments']]
def cov(segs):
    w = collections.Counter()
    for s in segs: w[bool(s['speaker'])] += len(s['text'].split())
    return w[True] * 100 // max(1, sum(w.values()))
def save(sid, parts, note=None):
    tr = {'language': 'en', 'languageLabel': a.LANGS['en'], 'parts': [{'title': t, 'segments': s} for t, s in parts]}
    if note: tr['speakerNote'] = note
    a.save('.', EV, sid, tr)
W = '--write' in sys.argv
NOTE = "Speaker names were added by Pace Production from the moderator's introductions and may not be exact."
# 1. revisions of live sessions: carry speaker names over
for sid in ['d1-03', 'd1-04', 'd1-05', 'd2-04', 'd2-10', 'd2-11', 'd2-14', 'd3-02', 'd3-03', 'd3-04', 'd3-06']:
    t, old = oldsegs(sid); new = transfer(newsegs(sid), old)
    print(f'{sid}: {cov(old)}% -> {cov(new)}%')
    if W: save(sid, [('', new)], t.get('speakerNote'))
# opening covers D1-01 + D1-02
t1, o1 = oldsegs('d1-01'); t2, o2 = oldsegs('d1-02')
for x in o1: x['_tag'] = 'd1-01|' + x['speaker']
for x in o2: x['_tag'] = 'd1-02|' + x['speaker']
segs = transfer(newsegs('opening'), o1 + o2)
first2 = next(i for i, s in enumerate(segs) if s['speaker'].startswith('d1-02|') and len(s['text'].split()) > 8)
split = lambda xs: [dict(x, speaker=x['speaker'].split('|', 1)[1] if '|' in x['speaker'] else '') for x in xs]
print('opening split ->', segs[first2]['text'][:80], '| d1-01', cov(split(segs[:first2])), '% d1-02', cov(split(segs[first2:])), '%')
if W: save('d1-01', [('', split(segs[:first2]))], NOTE); save('d1-02', [('', split(segs[first2:]))], NOTE)
# 2. SafeTag and Meta move from D2-09 to their own sessions; D2-09 gets its own file
t9, o9 = oldsegs('d2-09')
st = transfer(newsegs('safetag'), t9['parts'][0]['segments']); me = transfer(newsegs('meta'), t9['parts'][1]['segments'])
print('safetag', cov(st), '% meta', cov(me), '%')
if W:
    # programme: add the AD10 sessions that are not in the printed programme
    pp = f'data/{EV}/program.json'; P = json.load(open(pp)); have = {s['id'] for s in P['sessions']}
    extra = [
      ('d2-15', '2026-11-26', '14:30', '16:00', 'SafeTag Africa Hack Lab 2026: Final Pitch', 'Pitch event · AU Innovation Lab, AUC Egumeni Hub'),
      ('d2-16', '2026-11-26', '16:00', '17:30', 'Meta Masterclass: Building Your Presence and Staying Safe Online', 'Masterclass · Meta, AUC Egumeni Hub'),
      ('d3-09', '2026-11-27', '11:30', '12:15', 'Innovation Spotlight: Knowledge Sharing', 'AUC Egumeni Hub'),
      ('d3-10', '2026-11-27', '12:15', '13:00', 'CARMMA Plus: NextGen', 'AUC Egumeni Hub')]
    for sid, day, st_, en, title, kind in extra:
        if sid in have: continue
        P['sessions'].append({'id': sid, 'day': day, 'start': st_, 'end': en, 'sort': st_ + sid[-2:], 'timeLabel': None, 'room': 'AD10',
                              'title': title, 'kind': kind, 'closed': False, 'speakers': [], 'transcript': False})
    json.dump(P, open(pp, 'w'), ensure_ascii=False, indent=2)
    save('d2-15', [('', st)], NOTE); save('d2-16', [('', me)], NOTE)
    for sid in ['d2-03', 'd2-06', 'd2-07', 'd2-08', 'd2-09', 'd2-12', 'd3-05', 'd3-08']: save(sid, [('', newsegs(sid))])
    save('d3-09', [('', newsegs('spotlight'))]); save('d3-10', [('', newsegs('carmma'))])
