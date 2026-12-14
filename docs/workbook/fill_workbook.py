import sys, copy, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt

src, out = sys.argv[1], sys.argv[2]
d = docx.Document(src)
P = d.paragraphs
TITLE = 'AION – Autonomous Incident Observation and Navigation'
EXAM_NO = {'Aditya Bheke': '72331906F', 'Harshal Bhogawade': '72331908B', 'Malhar Bhoi': '72331910D'}
MEMBERS = [('Aditya Bheke', 'Project Leader', '7620166066'),
           ('Harshal Bhogawade', 'Member', '9373685636'),
           ('Malhar Bhoi', 'Member', '8237832141')]

def clean_rpr(rpr):
    if rpr is None: return None
    rpr = copy.deepcopy(rpr)
    for tag in ('w:strike', 'w:dstrike', 'w:highlight', 'w:shd'):
        for e in rpr.findall(qn(tag)): rpr.remove(e)
    return rpr

def add_run(p_el, text, rpr=None, bold=None):
    r = OxmlElement('w:r')
    if rpr is not None:
        rp = copy.deepcopy(rpr)
        if bold is not None:
            for e in rp.findall(qn('w:b')): rp.remove(e)
            if bold: rp.insert(0, OxmlElement('w:b'))
        r.append(rp)
    elif bold:
        rp = OxmlElement('w:rPr'); rp.append(OxmlElement('w:b')); r.append(rp)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t)
    p_el.append(r)
    return r

def set_par(p, parts):
    """Replace all runs of paragraph p with parts [(text, bold or None)], keeping the first run's formatting."""
    first = p.runs[0]._r.find(qn('w:rPr')) if p.runs else None
    rpr = clean_rpr(first)
    for r in list(p._p.findall(qn('w:r'))): p._p.remove(r)
    for text, bold in parts: add_run(p._p, text, rpr, bold)

def fill_cell(cell, text, ref_rpr=None, bold=None, ref_ppr=None, size=None, center=False, pad=False):
    p = cell.paragraphs[0]
    if ref_ppr is not None:
        old = p._p.find(qn('w:pPr'))
        if old is not None: p._p.remove(old)
        p._p.insert(0, copy.deepcopy(ref_ppr))
    if p.runs:
        set_par(p, [(text, bold)])
    else:
        add_run(p._p, text, clean_rpr(ref_rpr), bold)
    for r in p.runs:
        r.font.name = 'Times New Roman'
        if size: r.font.size = Pt(size)
    if center:
        p.alignment = 1
    if pad:
        p.paragraph_format.left_indent = Pt(3)

# 1. Group ID text box (both the DrawingML and VML copies)
for txbx in d.element.body.iter(qn('w:txbxContent')):
    for p_el in txbx.iter(qn('w:p')):
        txt = ''.join(t.text or '' for t in p_el.iter(qn('w:t')))
        if txt.replace(' ', '') == 'GroupID/No:':
            runs = p_el.findall(qn('w:r'))
            add_run(p_el, ' 42', runs[-1].find(qn('w:rPr')))

# 2. Project Syndicate table
t0 = d.tables[0]
ref = t0.rows[1].cells[1].paragraphs[0].runs[0]._r.find(qn('w:rPr'))
ref_ppr = t0.rows[1].cells[1].paragraphs[0]._p.find(qn('w:pPr'))
for i, (name, role, phone) in enumerate(MEMBERS, start=1):
    fill_cell(t0.rows[i].cells[1], f'{name}, {role}', ref, ref_ppr=ref_ppr)
    fill_cell(t0.rows[i].cells[2], phone, ref, ref_ppr=ref_ppr)

# 3. Cover fields
fields = {32: ('Project Title: ', TITLE),
          35: ('Project Domain/Area : ', 'Artificial Intelligence (AIOps), Large Language Models, DevOps (CI/CD)'),
          37: ('Project Guide (Internal) : ', 'Dr. Yogesh Bahendwar'),
          39: ('Project Guide (External) : ', 'Not Applicable'),
          41: ('Sponsorship: ', 'Not Applicable')}
for i, (label, value) in fields.items():
    assert P[i].text.strip().startswith(label.strip().split(':')[0]), (i, P[i].text[:30])
    set_par(P[i], [(label, None), (value, True)])

# 4. Undertaking
assert P[244].text.strip() == 'NAME OF COLLEGE'
set_par(P[244], [('AJEENKYA DY PATIL SCHOOL OF ENGINEERING, PUNE', None)])
assert P[249].text.startswith('We, the students')
set_par(P[249], [('We, the students of B.E. Computer Engineering hereby assure that we will follow all the rules and regulations '
                  'related to project activity for the academic year 2026-27. The Project titled ', None),
                 (f'“{TITLE}”', True)])
assert set(P[250].text.replace(' ', '')) == {'.'}
P[250]._p.getparent().remove(P[250]._p)
P = d.paragraphs
for k, (name, _, _) in zip(range(255 - 1, 258 - 1), MEMBERS):   # shifted by one after the removal
    n = P[k].text.strip()
    assert n in ('1.', '2.', '3.'), (k, n)
    set_par(P[k], [(f'{n}  {name}', None)])

# 5. Evaluation summary tables: serial numbers and names only (marks stay blank)
for ti in (13, 22):
    t = d.tables[ti]
    for i, (name, _, _) in enumerate(MEMBERS, start=1):
        fill_cell(t.rows[i].cells[0], str(i), size=11, center=True)
        fill_cell(t.rows[i].cells[1], EXAM_NO[name], size=10, center=True)
        fill_cell(t.rows[i].cells[2], name, size=11, pad=True)

# 6. Weekly schedule: planned milestones (date, remark and signature stay blank)
plan = {1: 'Formation and registration of project team',
        2: 'Project proposal (synopsis) prepared and submitted',
        3: 'Project proposal presentation',
        4: 'Project finalised, guide allotted; final proposal submitted',
        5: 'Literature survey completed (Project Review I)',
        6: 'Problem statement, objectives and scope finalised',
        7: 'Requirement analysis and SRS completed (Project Review II)',
        8: 'Feasibility study, cost estimate and risk analysis',
        9: 'System architecture and mathematical model',
        10: 'DFD, ER and UML diagrams; design completed (Project Review III)',
        11: 'Prototype (MVP) implemented and evaluated; work book verification',
        12: 'Preliminary project report (Stage I) submitted'}
for ti in (33, 34):
    for row in d.tables[ti].rows:
        wk = row.cells[1].text.strip()
        if wk.isdigit() and int(wk) in plan:
            fill_cell(row.cells[2], plan[int(wk)], size=10, pad=True)

d.save(out)
print('saved', out)
