import sys, docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

out = sys.argv[1]
d = docx.Document()
sec = d.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.0); sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.0)
st = d.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
st.paragraph_format.space_after = Pt(4); st.paragraph_format.line_spacing = 1.15

def para(text='', bold=False, size=None, align=None, after=None, italic=False):
    p = d.add_paragraph()
    if align is not None: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if text:
        r = p.add_run(text); r.bold = bold; r.italic = italic
        if size: r.font.size = Pt(size)
    return p
def rich(parts, style=None, after=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = d.add_paragraph(style=style); p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    for t, b in parts:
        r = p.add_run(t); r.bold = b
    return p
def head(t):
    p = para(t, bold=True, size=12, after=3); p.paragraph_format.space_before = Pt(8)
def bullet(parts):
    return rich(parts if isinstance(parts, list) else [(parts, False)], style='List Bullet', after=2)
def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement('w:shd')
    s.set(qn('w:val'), 'clear'); s.set(qn('w:color'), 'auto'); s.set(qn('w:fill'), fill); tcPr.append(s)

para('AJEENKYA DY PATIL SCHOOL OF ENGINEERING, PUNE — DEPARTMENT OF COMPUTER ENGINEERING', bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
para('Project Work Stage I (A.Y. 2026-27) — Group 42 — AION: Autonomous Incident Observation and Navigation', size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
para('BASE PAPER', bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)

head('1. Bibliographic details')
rich([('Y. Chen, H. Xie, M. Ma, Y. Kang, X. Gao, L. Shi, Y. Cao, X. Gao, H. Fan, M. Wen, J. Zeng, S. Ghosh, X. Zhang, C. Zhang, Q. Lin, S. Rajmohan, D. Zhang and T. Xu, ', False),
      ('“Automatic Root Cause Analysis via Large Language Models for Cloud Incidents,”', True),
      (' in Proc. 19th European Conference on Computer Systems (EuroSys ’24), Athens, Greece, Apr. 2024, ACM. DOI: 10.1145/3627703.3629553. Preprint: arXiv:2305.15778.', False)])
rich([('Institutions: ', True), ('Microsoft, University of Illinois at Urbana-Champaign, Peking University, Huazhong University of Science and Technology, National University of Singapore.', False)], after=2)

head('2. Why this paper was chosen as the base paper')
rich([('It is the published work closest to AION: it uses a large language model to find the root cause of real production incidents, from diagnostic data rather than from incident text alone. AION adopts its central ideas (give the LLM a curated, incident-specific context, show it similar past incidents, and ask for an explained diagnosis) and extends them past diagnosis to the faulty code change, a validated fix and a human-approved deployment.', False)])

head('3. Summary of the base paper')
rich([('Problem. ', True), ('Root-cause analysis (RCA) of cloud incidents is manual, slow and error-prone. Troubleshooting guides are too many to search quickly and fall out of date, and an earlier approach that fine-tuned an LLM on incident titles and summaries misses diagnostic signals, is costly to keep up to date and can hallucinate.', False)])
rich([('Approach (RCACopilot). ', True), ('An on-call system with two parts:', False)], after=2)
bullet([('Diagnostic information collection: ', True), ('engineers build an incident handler for each alert type, a workflow of reusable actions that queries logs, traces and other sources for that incident.', False)])
bullet([('Root-cause prediction: ', True), ('an LLM summarises the collected information; embedding-based nearest-neighbour search selects similar past incidents as examples; chain-of-thought prompting then predicts the root-cause category (or “unseen incident”) and writes an explanation for the engineer.', False)])
rich([('Evaluation. ', True), ('One year of 653 labelled incidents from Microsoft’s Transport (e-mail) service. With GPT-4, RCACopilot reaches a Micro-F1 of 0.766 and a Macro-F1 of 0.533, against 0.103 and 0.144 for a fine-tuned GPT-3.5 baseline, with an average inference time of about 4.2 s per incident. The collection component has been used at Microsoft for over four years.', False)])
rich([('Gap that AION addresses. ', True), ('RCACopilot stops at an explained root-cause category. It does not locate the code change that caused the incident, generate or test a fix, or control how a fix reaches production.', False)])

d.add_page_break()
head('4. Base paper compared with AION')
rows = [
    ('Aspect', 'Base paper (RCACopilot)', 'AION (our project)'),
    ('Input', 'Alerts from existing monitors and diagnostic data collected by hand-built handlers', 'Structured application logs, Git history and deployment records'),
    ('Detection', 'Relies on existing monitors', 'Own deduplication into error signatures and spike detection'),
    ('Context for the LLM', 'Summarised diagnostic data and similar past incidents', 'Evidence pack with IDs: logs, stack trace, ranked suspect commits and diffs, code, similar past incidents'),
    ('Output', 'Root-cause category and explanation', 'Evidence-cited diagnosis, culprit commit, code patch and regression test'),
    ('Hallucination control', 'Examples and chain-of-thought prompting', 'Every claim must cite an evidence ID; unsupported claims lower the confidence'),
    ('Fix and validation', 'Not covered', 'Patch on an isolated branch; compile, tests, staging, replay of failing requests'),
    ('Deployment', 'Not covered', 'Only after human approval of the exact validated commit; recovery verified'),
    ('LLM', 'GPT-4 / GPT-3.5 (OpenAI)', 'Claude API or a local model (Ollama); deterministic fallback'),
    ('Evaluation scale', '653 real Microsoft incidents', 'Prototype on 4 seeded scenarios (small; extended in Semester II)'),
]
t = d.add_table(rows=len(rows), cols=3); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
t.autofit = False
lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(lay)
for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), [Cm(3.3), Cm(6.6), Cm(6.6)]):
    gc.set(qn('w:w'), str(int(w.cm * 567)))
W = [Cm(3.3), Cm(6.6), Cm(6.6)]
for i, row in enumerate(rows):
    for j, txt in enumerate(row):
        c = t.cell(i, j); c.width = W[j]
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.1; p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt); r.font.size = Pt(10.5); r.bold = (i == 0 or j == 0)
        if i == 0: shade(c, 'D9D9D9')

head('5. Contribution of AION beyond the base paper')
for x in ['Connects detection, change correlation, diagnosis, repair, validation and deployment in one closed loop.',
          'Explainable ranking of suspect commits from git blame, function scope, dependency overlap and deployment timing.',
          'Deterministic validation of every AI patch, with a bounded repair loop and a revert fallback.',
          'A human approval gate bound to the validated commit SHA, enforced by a state machine, with an append-only audit trail.']:
    bullet(x)
d.save(out)
print('saved', out)
