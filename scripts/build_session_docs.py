#!/usr/bin/env python3
"""One Word file per published session, in room/day folders like the crew's Drive (AUDITORIUM/DAY 1/...).
Usage: build_session_docs.py <event-slug> <out-dir>. Prints a manifest (JSON) of folder -> files."""
import json, sys, datetime, re
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.oxml.ns import qn
slug, outdir = sys.argv[1], Path(sys.argv[2])
R = Path(__file__).resolve().parent.parent; D = R / 'data' / slug
ev = json.loads((D / 'event.json').read_text()); prog = json.loads((D / 'program.json').read_text())
base = json.loads((R / 'data/config.json').read_text()).get('baseUrl', 'https://events.pace.rw/')
hexrgb = lambda h: RGBColor.from_string(h.lstrip('#').upper())
ACC, INK, GREY = hexrgb(ev.get('accent', '#C4A454')), hexrgb(ev.get('ink', '#18160F')), RGBColor(0x6B, 0x65, 0x60)
daynum = {d['date']: i + 1 for i, d in enumerate(prog.get('days', []))}
sess = [s for s in prog['sessions'] if s.get('transcript') and not s.get('closed')]
manifest = {}
for s in sess:
    tr = json.loads((D / 'transcripts' / f"{s['id']}.json").read_text())
    doc = Document(); sec = doc.sections[0]; sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(2.2)
    st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11); st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
    def para(text='', size=None, color=None, bold=False, italic=False, before=None, after=None):
        p = doc.add_paragraph(); r = p.add_run(text); r.bold, r.italic = bold, italic
        if size: r.font.size = Pt(size)
        if color is not None: r.font.color.rgb = color
        if before is not None: p.paragraph_format.space_before = Pt(before)
        if after is not None: p.paragraph_format.space_after = Pt(after)
        return p
    if ev.get('logo') and (R / ev['logo']).exists(): doc.add_paragraph().add_run().add_picture(str(R / ev['logo']), width=Cm(5))
    para(ev['name'].upper() + ' · ' + datetime.date.fromisoformat(s['day']).strftime('%A %d %B %Y').replace(' 0', ' '), 9, ACC, True, after=2)
    para(s['title'], 18, INK, True, after=4)
    meta = [s['id'].upper(), s.get('timeLabel') or f"{s['start']} to {s['end']}", s.get('room') or '', s.get('kind') or '']
    para(' · '.join(m for m in meta if m), 9.5, GREY, after=3)
    if s.get('speakers'): para('Speakers: ' + '; '.join(p['name'] + (f" ({p['role']})" if p.get('role') else '') for p in s['speakers']), 9.5, GREY, after=3)
    para(f"Online: {base}#s-{slug}--{s['id']}", 8.5, GREY, after=4)
    if tr.get('speakerNote'): para(tr['speakerNote'], 8.5, GREY, italic=True, after=12)
    named = bool(tr.get('speakerNote'))
    for part in tr['parts']:
        if part.get('title'): para(part['title'], 12, ACC, True, before=12, after=4)
        prev = None
        for seg in part['segments']:
            who = seg.get('speaker') or ''
            if who != prev and (who or (named and prev)):
                para(who or 'Speaker not identified', 10, INK if who else GREY, bold=bool(who), italic=not who, before=8, after=1)
            prev = who
            p = doc.add_paragraph()
            if seg.get('time'):
                r = p.add_run(seg['time'] + '  '); r.font.size = Pt(8.5); r.font.color.rgb = GREY
            p.add_run(seg['text'])
    room = (s.get('room') or 'OTHER').upper()
    folder = f"{room}/DAY {daynum.get(s['day'], '')}".strip()
    fname = re.sub(r'[\\/:*?"<>|]', '', f"{s['id'].upper()} {s['title']}").strip() + '.docx'
    (outdir / folder).mkdir(parents=True, exist_ok=True); doc.save(outdir / folder / fname)
    manifest.setdefault(folder, []).append(fname)
print(json.dumps(manifest, indent=1, ensure_ascii=False))
