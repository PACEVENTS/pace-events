#!/usr/bin/env python3
"""Build one downloadable Word file (and a PDF copy) with every published transcript of an event.
Usage: build_transcript_book.py <event-slug>
Writes data/<slug>/downloads/<file>.docx and .pdf, and records them in event.json under "downloads"
so the event page shows a "Download all transcripts" button. Closed sessions are never included."""
import json, sys, subprocess, datetime, re
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

slug = sys.argv[1]
R = Path(__file__).resolve().parent.parent
D = R / 'data' / slug
ev = json.loads((D / 'event.json').read_text()); prog = json.loads((D / 'program.json').read_text())
base = json.loads((R / 'data/config.json').read_text()).get('baseUrl', 'https://events.pace.rw/')
hexrgb = lambda h: RGBColor.from_string(h.lstrip('#').upper())
ACC, INK, GREY = hexrgb(ev.get('accent', '#C4A454')), hexrgb(ev.get('ink', '#18160F')), RGBColor(0x6B, 0x65, 0x60)
days = {d['date']: d.get('label', '') for d in prog.get('days', [])}
sess = sorted([s for s in prog['sessions'] if s.get('transcript') and not s.get('closed')], key=lambda s: (s['day'], s.get('sort') or s['start'], s['id']))

def fmtday(iso):
    d = datetime.date.fromisoformat(iso); return d.strftime('%A %d %B %Y').replace(' 0', ' ')
doc = Document()
sec = doc.sections[0]; sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for m in ('left_margin', 'right_margin'): setattr(sec, m, Cm(2.2))
sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for name, size, col in (('Heading 1', 20, INK), ('Heading 2', 15, INK), ('Heading 3', 12, ACC)):
    h = doc.styles[name]; h.font.name = 'Calibri'; h.font.size = Pt(size); h.font.color.rgb = col; h.font.bold = True
    h.element.rPr.rFonts.set(qn('w:asciiTheme'), 'minorHAnsi') if False else None

def para(text='', size=None, color=None, bold=False, italic=False, align=None, after=None, before=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold, r.italic = bold, italic
    if size: r.font.size = Pt(size)
    if color is not None: r.font.color.rgb = color
    if align is not None: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if before is not None: p.paragraph_format.space_before = Pt(before)
    return p
def footer():
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{ev['name']} · Session transcripts · Page "); r.font.size = Pt(8); r.font.color.rgb = GREY
    for t, txt in (('begin', None), (None, 'PAGE'), ('end', None)):
        run = p.add_run(); run.font.size = Pt(8); run.font.color.rgb = GREY
        if t: el = OxmlElement('w:fldChar'); el.set(qn('w:fldCharType'), t); run._r.append(el)
        else: el = OxmlElement('w:instrText'); el.set(qn('xml:space'), 'preserve'); el.text = txt; run._r.append(el)
footer()

# cover
logo = R / ev['logo'] if ev.get('logo') else None
if logo and logo.exists():
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(60); p.add_run().add_picture(str(logo), width=Cm(8))
para(ev['name'], 28, INK, True, before=24, after=4)
para('Session transcripts', 18, ACC, after=18)
start, end = ev.get('startDate'), ev.get('endDate')
para(f"{fmtday(start)} to {fmtday(end)}" + (f" · {ev['venue']}" if ev.get('venue') else ''), 11, GREY, after=2)
words = sum(len(x['text'].split()) for s in sess for p_ in json.loads((D / 'transcripts' / f"{s['id']}.json").read_text())['parts'] for x in p_['segments'])
para(f"{len(sess)} sessions · about {words:,} words · compiled {datetime.date.today().strftime('%d %B %Y').lstrip('0')}", 11, GREY, after=24)
para('Transcripts were produced from the session recordings and lightly edited. Where speaker names appear, they were added from the '
     "moderator's introductions and may not be exact; passages where the speaker could not be identified are marked as such. "
     'Sessions held by invitation only are not included.', 9.5, GREY, italic=True)
para('Powered by Pace Production · pace.rw', 9, GREY, before=40)
doc.add_page_break()

# contents
doc.add_heading('Contents', level=1)
cur = None
for s in sess:
    if s['day'] != cur:
        cur = s['day']; para(f"{days.get(cur, '')} · {fmtday(cur)}".strip(' ·'), 11, ACC, True, before=8, after=2)
    p = para(after=1); r = p.add_run(f"{s['id'].upper()}   "); r.font.size = Pt(9.5); r.font.color.rgb = GREY; r.bold = True
    r = p.add_run(s['title']); r.font.size = Pt(10)
    r = p.add_run(f"   {s.get('timeLabel') or (s['start'] + '–' + s['end'])}{' · ' + s['room'] if s.get('room') else ''}"); r.font.size = Pt(9); r.font.color.rgb = GREY

# sessions
cur = None
for s in sess:
    tr = json.loads((D / 'transcripts' / f"{s['id']}.json").read_text())
    doc.add_page_break()
    if s['day'] != cur:
        cur = s['day']; para(f"{days.get(cur, '')} · {fmtday(cur)}".strip(' ·').upper(), 9, ACC, True, after=2)
    doc.add_heading(s['title'], level=2)
    meta = [s['id'].upper(), s.get('timeLabel') or f"{s['start']} to {s['end']}", s.get('room') or '', s.get('kind') or '']
    para(' · '.join(m for m in meta if m), 9.5, GREY, after=4)
    if s.get('speakers'):
        para('Speakers: ' + '; '.join(p_['name'] + (f" ({p_['role']})" if p_.get('role') else '') for p_ in s['speakers']), 9.5, GREY, after=4)
    para(f"Online: {base}#s-{slug}--{s['id']}", 8.5, GREY, after=10)
    named = bool(tr.get('speakerNote'))
    for part in tr['parts']:
        if part.get('title'): doc.add_heading(part['title'], level=3)
        prev = None
        for seg in part['segments']:
            who = seg.get('speaker') or ''
            if who != prev and (who or (named and prev)):
                p = para(who or 'Speaker not identified', 10, INK if who else GREY, bold=bool(who), italic=not who, before=8, after=1)
            prev = who
            p = doc.add_paragraph()
            if seg.get('time'):
                r = p.add_run(seg['time'] + '  '); r.font.size = Pt(8.5); r.font.color.rgb = GREY
            p.add_run(seg['text'])

out = D / 'downloads'; out.mkdir(exist_ok=True)
short = re.sub(r'[^A-Za-z0-9]+', '-', ev['name']).strip('-')
name = f"{short}-All-Session-Transcripts"
for old in out.glob('*'): old.unlink()
docx_path = out / f'{name}.docx'; doc.save(docx_path)
subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', str(out), str(docx_path)], check=True, capture_output=True, timeout=600)
ev['downloads'] = [{'label': 'Word', 'href': f'data/{slug}/downloads/{name}.docx'}, {'label': 'PDF', 'href': f'data/{slug}/downloads/{name}.pdf'}]
(D / 'event.json').write_text(json.dumps(ev, ensure_ascii=False, indent=2))
print(len(sess), 'sessions', words, 'words ->', docx_path.name, round(docx_path.stat().st_size / 1e6, 2), 'MB;', round((out / f'{name}.pdf').stat().st_size / 1e6, 2), 'MB pdf')
