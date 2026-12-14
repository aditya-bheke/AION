"""Layout fixes for the Project Work Book (run after fill.py)."""
import sys, copy, re, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

src, out = sys.argv[1], sys.argv[2]
d = docx.Document(src)
body = d.element.body
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'

def run_of(el):
    while el is not None and el.tag != qn('w:r'):
        el = el.getparent()
    return el

# 1. remove drawn page frames (and the landscape frame) ---------------------------------
removed = 0
for anchor in list(body.iter('{%s}anchor' % WP)):
    ext = anchor.find('{%s}extent' % WP)
    cx, cy = int(ext.get('cx')), int(ext.get('cy'))
    name = anchor.find('{%s}docPr' % WP).get('name')
    is_frame = (5_900_000 < cx < 5_950_000 and cy > 8_000_000) or name == 'Graphic 64'
    is_qac = name == 'Group 40'
    if is_frame or is_qac:
        r = run_of(anchor)
        if r is not None and r.getparent() is not None:
            r.getparent().remove(r); removed += 1
# VML-only copies of frames, if any are left
for sh in list(body.iter('{urn:schemas-microsoft-com:vml}shape')):
    st = sh.get('style', '')
    if 'width:466.45pt' in st or 'width:748.7pt' in st:
        r = run_of(sh)
        if r is not None and r.getparent() is not None:
            r.getparent().remove(r); removed += 1
print('frames/objects removed:', removed)

# 2. real page borders on every section ----------------------------------------------------
ORDER = ['headerReference', 'footerReference', 'footnotePr', 'endnotePr', 'type', 'pgSz', 'pgMar', 'paperSrc']
n_sec = 0
for sp in body.iter(qn('w:sectPr')):
    for old in sp.findall(qn('w:pgBorders')): sp.remove(old)
    pb = OxmlElement('w:pgBorders'); pb.set(qn('w:offsetFrom'), 'page')
    for side in ('top', 'left', 'bottom', 'right'):
        e = OxmlElement(f'w:{side}')
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '6'); e.set(qn('w:space'), '24'); e.set(qn('w:color'), '000000')
        pb.append(e)
    idx = 0
    for i, child in enumerate(sp):
        if child.tag.split('}')[1] in ORDER: idx = i + 1
    sp.insert(idx, pb); n_sec += 1
    # keep body text clear of the footer text box (it sits ~66 pt above the page bottom)
    mar = sp.find(qn('w:pgMar'))
    if mar is not None and int(mar.get(qn('w:bottom'))) < 1500:
        mar.set(qn('w:bottom'), '1500')
# the first section has no section before it, so a 'continuous' type there means nothing in Word
# but stops some viewers from drawing the first page's border
first = next(body.iter(qn('w:sectPr')))
for ty in first.findall(qn('w:type')): first.remove(ty)
print('sections with page border:', n_sec)

# 3. score-sheet headings: full width so they fit above their tables ------------------------
P = d.paragraphs
for p in P:
    t = p.text.strip()
    if re.match(r'^PROJECT REVIEW\s*[–-]\s*(I|III|IV)\s+STUDENT', t) or t == 'STUDENT PERFORMANCE EVALUATION':
        ppr = p._p.get_or_add_pPr()
        for ind in ppr.findall(qn('w:ind')): ppr.remove(ind)
        p.alignment = 1
        if t.endswith('PERFORMANCE'):   # its last word sat in the removed graphic
            r = copy.deepcopy(p.runs[-1]._r)
            for tt in r.findall(qn('w:t')): tt.text = ' EVALUATION'; tt.set(qn('xml:space'), 'preserve')
            p._p.append(r)
        print('heading fixed:', p.text.strip())

# 3b. move the three floating score tables up a little so their bottom edge clears the note below
moved = 0
for anchor in body.iter('{%s}anchor' % WP):
    if anchor.find('{%s}docPr' % WP).get('name') in ('Textbox 34', 'Textbox 56', 'Textbox 60'):
        off = anchor.find('{%s}positionV/{%s}posOffset' % (WP, WP))
        off.text = str(int(off.text) - 190500)          # 15 pt
        moved += 1
for sh in body.iter('{urn:schemas-microsoft-com:vml}shape'):
    st = sh.get('style', '')
    if 'margin-left:105pt' in st and 'margin-top:69.55pt' in st:
        sh.set('style', st.replace('margin-top:69.55pt', 'margin-top:54.55pt')); moved += 1
print('score tables moved up:', moved)

# 4. contents page: move "37" onto the Annexure IX row ---------------------------------------
for t in d.tables[:3]:
    for row in t.rows:
        for c in row.cells:
            texts = [x.text.strip() for x in c.paragraphs]
            if texts[:2] == ['22', '23'] and '37' in texts:
                p37 = c.paragraphs[texts.index('37')]
                blank = copy.deepcopy(p37._p)
                for r in blank.findall(qn('w:r')): blank.remove(r)
                p37._p.addprevious(blank)
                print('TOC: moved 37 down one line')

# 5. sponsorship details from the Source Tech letter ----------------------------------------
def set_value(label, value):
    for p in d.paragraphs:
        if p.text.strip().startswith(label):
            runs = p.runs
            runs[-1].text = value
            for r in runs[1:-1]: r._r.getparent().remove(r._r)
            print('set', label, '->', value); return
    raise SystemExit('label not found: ' + label)
set_value('Project Guide (External)', 'Mr. Gokul Subhash Ghate (Source Tech, Pune)')
set_value('Sponsorship', 'Source Tech, Pune (non-financial technical support)')

# 6. page 3: even spacing for the five project fields ------------------------------------
from docx.shared import Pt
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
P = d.paragraphs
ti = next(i for i, p in enumerate(P) if p.text.startswith('Project Title:'))
si = next(i for i, p in enumerate(P) if p.text.startswith('Sponsorship:'))
start = ti
while P[start - 1].text == '' and P[start - 1]._p.getparent().tag == W + 'body':
    start -= 1                       # empty paragraphs between the table and the title
block = P[start:si + 1]
fields = [p for p in block if p.text.strip()]
removed = 0
for p in block:
    if p.text == '':
        assert not p._p.findall('.//' + W + 'drawing') and p._p.find('.//' + W + 'sectPr') is None
        p._p.getparent().remove(p._p); removed += 1
ref_left = next(p for p in fields if p.text.startswith('Project Domain')).paragraph_format.left_indent
for i, p in enumerate(fields):
    pf = p.paragraph_format
    pf.space_before = Pt(22 if i == 0 else 14)
    pf.space_after = Pt(0)
    pf.left_indent = ref_left
hdr = next(p for p in d.paragraphs if p.text.strip() == 'Project Syndicate')
hdr.paragraph_format.space_after = Pt(12)
print('page 3: removed', removed, 'empty paragraphs; spaced', len(fields), 'fields evenly')

d.save(out)
print('saved', out)
