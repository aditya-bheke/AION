import sys, copy, docx
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

d = docx.Document(sys.argv[1])
def sty(name):
    for s in d.styles:
        if s.name.lower() == name.lower(): return s
for nm in ['Normal', 'Body Text', 'First Paragraph', 'Compact', 'Bibliography']:
    s = sty(nm)
    if s is not None:
        s.font.name = 'Times New Roman'; s.font.size = Pt(10)
        s.element.get_or_add_rPr()
        rf = s.element.rPr.find(qn('w:rFonts'))
        if rf is None: rf = OxmlElement('w:rFonts'); s.element.rPr.append(rf)
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), 'Times New Roman')
from docx.shared import RGBColor
def runs_fmt(p, size=None, bold=None, italic=None, sc=None):
    for r in p.runs:
        r.font.name = 'Times New Roman'; r.font.color.rgb = RGBColor(0, 0, 0)
        if size: r.font.size = Pt(size)
        if bold is not None: r.font.bold = bold
        if italic is not None: r.font.italic = italic
        if sc is not None: r.font.small_caps = sc
def pf(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=4, first=0.14):
    p.alignment = align; f = p.paragraph_format
    f.space_before = Pt(before); f.space_after = Pt(after); f.first_line_indent = Inches(first) if first else None
    f.line_spacing = 1.0

ROMAN = ['I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII']
h1 = h2 = 0
for p in d.paragraphs:
    sn = p.style.name.lower(); t = p.text
    if sn == 'heading 1':
        if t.strip() == 'Acknowledgment':
            p.text = 'Acknowledgment'
        else:
            p.text = f'{ROMAN[h1]}. {t.strip()}'; h1 += 1
        h2 = 0
        pf(p, WD_ALIGN_PARAGRAPH.CENTER, 8, 4, 0); runs_fmt(p, 10, False, False, True)
    elif sn == 'heading 2':
        p.text = f'{chr(65 + h2)}. {t.strip()}'; h2 += 1
        pf(p, WD_ALIGN_PARAGRAPH.LEFT, 6, 3, 0); runs_fmt(p, 10, False, True)
    elif t.startswith('TABCAP '):
        lab, cap = t[7:].split('|', 1)
        for r in list(p.runs): r._r.getparent().remove(r._r)
        r = p.add_run(lab); r.add_break(); p.add_run(cap)
        pf(p, WD_ALIGN_PARAGRAPH.CENTER, 8, 3, 0); runs_fmt(p, 8, False, False, True)
        p.paragraph_format.keep_with_next = True
    elif t.startswith('FIGCAP '):
        txt = t[7:]
        for r in list(p.runs): r._r.getparent().remove(r._r)
        p.add_run(txt); pf(p, WD_ALIGN_PARAGRAPH.LEFT, 2, 8, 0); runs_fmt(p, 8)
    elif t.startswith('TABNOTE '):
        txt = t[8:]
        for r in list(p.runs): r._r.getparent().remove(r._r)
        p.add_run(txt); pf(p, WD_ALIGN_PARAGRAPH.LEFT, 1, 6, 0); runs_fmt(p, 7)
    elif t.startswith('Abstract') or t.startswith('Index Terms'):
        pf(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 6, 0.14); runs_fmt(p, 9, True)
    elif t.startswith('[') and sn in ('bibliography', 'normal', 'body text', 'first paragraph'):
        pf(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 2, 0); p.paragraph_format.left_indent = Inches(0.3); p.paragraph_format.first_line_indent = Inches(-0.3)
        runs_fmt(p, 8)
    elif p.inline_shapes if hasattr(p, 'inline_shapes') else False:
        pass
    else:
        if t.strip(): pf(p); runs_fmt(p, 10)
# references heading before first bibliography entry
for p in d.paragraphs:
    if p.text.startswith('[1]'):
        h = p.insert_paragraph_before('References'); pf(h, WD_ALIGN_PARAGRAPH.CENTER, 8, 4, 0); runs_fmt(h, 10, False, False, True); break
# images: full text width
for sh in d.inline_shapes:
    r = sh.width / sh.height; sh.width = Inches(7.0); sh.height = int(sh.width / r)
for p in d.paragraphs:
    if p._p.findall('.//' + qn('w:drawing')): p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
# tables: borders, fonts
def border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr(); b = tcPr.find(qn('w:tcBorders'))
    if b is None: b = OxmlElement('w:tcBorders'); tcPr.append(b)
    for e, v in edges.items():
        x = OxmlElement(f'w:{e}'); x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), str(v)); x.set(qn('w:color'), '000000'); b.append(x)
for t in d.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    n = len(t.rows)
    for i, row in enumerate(t.rows):
        for c in row.cells:
            for p in c.paragraphs:
                pf(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 0); runs_fmt(p, 8, bold=(i == 0))
            e = {}
            if i == 0: e['top'] = 8; e['bottom'] = 4
            if i == n - 1: e['bottom'] = 8
            if e: border(c, **e)
# fixed column widths that fit one text column (3.45 in)
WIDTHS = [[1.0, 0.44, 1.14, 0.87], [1.0, 0.44, 1.14, 0.87], [1.08, 0.44, 1.1, 0.83], [1.35, 0.35, 0.35, 0.35, 0.35, 0.35, 0.35]]
for t, ws in zip(d.tables, WIDTHS):
    tw = int(sum(ws) * 1440)
    tblPr = t._tbl.tblPr
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    w_el = tblPr.find(qn('w:tblW'))
    if w_el is None: w_el = OxmlElement('w:tblW'); tblPr.append(w_el)
    w_el.set(qn('w:type'), 'dxa'); w_el.set(qn('w:w'), str(tw))
    for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), ws): gc.set(qn('w:w'), str(int(w * 1440)))
    for row in t.rows:
        for c, w in zip(row.cells, ws):
            tcPr = c._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn('w:tcW')): tcPr.remove(old)
            e = OxmlElement('w:tcW'); e.set(qn('w:w'), str(int(w * 1440))); e.set(qn('w:type'), 'dxa'); tcPr.insert(0, e)
            if len(ws) == 7:
                for p in c.paragraphs:
                    runs_fmt(p, 7)
                    if c is not row.cells[0]: p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# title + 2x2 authors at the top (single column), body in two columns
first = d.paragraphs[0]
title = first.insert_paragraph_before('Large Language Models for Incident Management in Software Operations: A Review from Log Analysis to Validated Remediation')
pf(title, WD_ALIGN_PARAGRAPH.CENTER, 0, 12, 0); runs_fmt(title, 22)
authors = [('Aditya Bheke', 'aditya.bheke@dypic.in'), ('Harshal Bhogawade', 'harshal.bhogawade@dypic.in'),
           ('Malhar Bhoi', 'malhar.bhoi@dypic.in'), ('Dr. Yogesh Bahendwar', 'yogesh.bahendwar@dypic.in')]
tbl = d.add_table(rows=2, cols=3); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
colw = [Inches(2.6), Inches(1.6), Inches(2.6)]
lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tbl._tbl.tblPr.append(lay)
for gc, w in zip(tbl._tbl.tblGrid.findall(qn('w:gridCol')), colw): gc.set(qn('w:w'), str(int(w.inches * 1440)))
for row in tbl.rows:
    for c, w in zip(row.cells, colw): c.width = w
for i, (nm, mail) in enumerate(authors):
    cell = tbl.rows[i // 2].cells[0 if i % 2 == 0 else 2]
    lines = [(nm, 11, False), ('Dept. of Computer Engineering', 10, True), ('Ajeenkya D Y Patil School of Engineering', 10, True), ('Pune, India', 10, False), (mail, 10, False)]
    for j, (tx, sz, it) in enumerate(lines):
        p = cell.paragraphs[0] if j == 0 else cell.add_paragraph()
        r = p.add_run(tx); r.font.size = Pt(sz); r.font.italic = it; r.font.name = 'Times New Roman'
        pf(p, WD_ALIGN_PARAGRAPH.CENTER, 0, (12 if j == 4 else 0), 0)
title._p.addnext(tbl._tbl)
# sections: page 1 header single column; then two columns; figure* full width
def sect(cols, first_section=False):
    sp = OxmlElement('w:sectPr')
    if not first_section:
        ty = OxmlElement('w:type'); ty.set(qn('w:val'), 'continuous'); sp.append(ty)
    pg = OxmlElement('w:pgSz'); pg.set(qn('w:w'), '12240'); pg.set(qn('w:h'), '15840'); sp.append(pg)
    mar = OxmlElement('w:pgMar')
    for k, v in (('top', 1080), ('right', 900), ('bottom', 1440), ('left', 900), ('header', 720), ('footer', 720), ('gutter', 0)): mar.set(qn(f'w:{k}'), str(v))
    sp.append(mar)
    co = OxmlElement('w:cols'); co.set(qn('w:num'), str(cols)); co.set(qn('w:space'), '360'); sp.append(co)
    return sp
body = d.element.body
def end_section_before(par_el, cols, first_section=False):
    p = OxmlElement('w:p'); ppr = OxmlElement('w:pPr'); ppr.append(sect(cols, first_section)); p.append(ppr)
    par_el.addprevious(p)
abs_p = next(p for p in d.paragraphs if p.text.startswith('Abstract'))
end_section_before(abs_p._p, 1, True)                       # title block: 1 column
fig_p = next(p for p in d.paragraphs if p._p.findall('.//' + qn('w:drawing')))
cap_p = next(p for p in d.paragraphs if p.text.startswith('Fig. 1.'))
end_section_before(fig_p._p, 2)                             # text before the figure: 2 columns
nxt = cap_p._p.getnext()
end_section_before(nxt, 1)                                  # the figure + caption: full width
final = body.find(qn('w:sectPr'))
if final is not None: body.remove(final)
body.append(sect(2))                                        # rest: 2 columns
d.core_properties.title = 'LLMs for Incident Management in Software Operations: A Review'
d.core_properties.author = 'Aditya Bheke, Harshal Bhogawade, Malhar Bhoi, Yogesh Bahendwar'
d.save(sys.argv[2]); print('saved')
