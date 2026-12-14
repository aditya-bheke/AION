"""Build the Project Stage I exam deck from the Review 2 deck (same college format)."""
import copy, sys
from pptx import Presentation
from pptx.util import Emu, Inches, Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree

SRC, OUT, DIAG = sys.argv[1], sys.argv[2], sys.argv[3]
prs = Presentation(SRC)
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'

# ---------------------------------------------------------------- helpers
def card(slide, x, y, w, h, name='card'):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.name = name
    s.adjustments[0] = 0.07
    s.fill.solid(); s.fill.fore_color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
    s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ''
    return s

def badge(slide, x, y, text, size=0.95):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(size), Inches(size))
    s.adjustments[0] = 0.17
    s.fill.solid(); s.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
    s.line.fill.background(); s.shadow.inherit = False
    tf = s.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = 2
    r = p.add_run(); r.text = text; r.font.size = Pt(26); r.font.bold = True; r.font.name = 'Calibri'
    r.font.color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
    return s

def textbox(slide, x, y, w, h, paras, size=25, bullet=True, bold_heads=True, anchor='t', align=None, color='tx1'):
    """paras: list of str or (head, body) tuples. Bullets mimic the source deck."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf._txBody.find(qn('a:bodyPr')).set('anchor', anchor)
    first = True
    for item in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        pPr = p._p.get_or_add_pPr()
        if bullet:
            pPr.set('marL', '381000'); pPr.set('indent', '-381000')
            for tag, val in (('a:lnSpc', None), ('a:spcAft', '1200')):
                pass
            sa = etree.SubElement(pPr, qn('a:spcAft')); etree.SubElement(sa, qn('a:spcPts')).set('val', '1100')
            etree.SubElement(pPr, qn('a:buSzPct')).set('val', '100000')
            etree.SubElement(pPr, qn('a:buChar')).set('char', '•')
        else:
            sa = etree.SubElement(pPr, qn('a:spcAft')); etree.SubElement(sa, qn('a:spcPts')).set('val', '800')
            etree.SubElement(pPr, qn('a:buNone'))
        if align is not None: p.alignment = align
        segs = [(item[0], True), (item[1], False)] if isinstance(item, tuple) else [(item, False)]
        for t, b in segs:
            r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.bold = b and bold_heads
            if color == 'tx1': r.font.color.theme_color = MSO_THEME_COLOR.TEXT_1
            else: r.font.color.rgb = RGBColor.from_string(color)
    return tb

def heading(slide, x, y, w, text, size=27):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.6))
    tb.text_frame.word_wrap = True; tb.text_frame.auto_size = MSO_AUTO_SIZE.NONE
    tf = tb.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf._txBody.find(qn('a:bodyPr')).set('anchor', 'ctr')
    tf.paragraphs[0].alignment = 1
    r = tf.paragraphs[0].add_run(); r.text = text; r.font.size = Pt(size); r.font.bold = True
    r.font.name = 'Calibri'; r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    return tb

def new_slide(title):
    layout = next(l for l in prs.slide_layouts if l.name == 'COLLEGE_CONTENT')
    s = prs.slides.add_slide(layout)
    for ph in s.placeholders:
        if ph.placeholder_format.idx == 105:
            ph.text_frame.text = title
            r = ph.text_frame.paragraphs[0].runs[0]; r.font.size = Pt(66)
            r.font.color.theme_color = MSO_THEME_COLOR.TEXT_2
            ph.text_frame.paragraphs[0].alignment = 2
    return s

def picture_fit(slide, path, x, y, w, h):
    from PIL import Image
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))

def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def find_text(slide, startswith):
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip().startswith(startswith):
            return sh
    raise KeyError(startswith)

orig = list(prs.slides)   # 15 slides of Review 2

# ---------------------------------------------------------------- title slide
t = orig[0]
sh = find_text(t, 'A Project Review 2 Presentation on')
sh.text_frame.paragraphs[0].runs[0].text = 'A Project Stage I Presentation on'
for r in sh.text_frame.paragraphs[0].runs[1:]: r.text = ''
gsh = find_text(t, 'Under the guidance of')
sup = t.shapes.add_textbox(gsh.left, gsh.top - Inches(0.55), gsh.width, Inches(0.45))
tf = sup.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = gsh.text_frame.margin_left, gsh.text_frame.margin_right, 0, 0
p = tf.paragraphs[0]; p.alignment = 3
r1 = p.add_run(); r1.text = 'Industry support :  '; r1.font.bold = True
r2 = p.add_run(); r2.text = 'Source Tech, Pune'
src_run = gsh.text_frame.paragraphs[0].runs[0]
for r in (r1, r2):
    r.font.size = src_run.font.size or Pt(20)
    r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
sub = find_text(t, 'Group')  if any(s.has_text_frame and s.text_frame.text.startswith('Group') for s in t.shapes) else None

# ---------------------------------------------------------------- new: Base paper
bp = new_slide('Base Paper')
card(bp, 1.2, 2.35, 9.55, 8.8); card(bp, 11.25, 2.35, 9.55, 8.8)
badge(bp, 1.7, 2.8, 'BP'); heading(bp, 2.9, 2.97, 7.6, 'RCACopilot (EuroSys 2024)')
textbox(bp, 1.7, 3.95, 8.6, 1.5, ['Y. Chen et al., “Automatic Root Cause Analysis via Large Language Models for Cloud Incidents,” Proc. EuroSys ’24, ACM, 2024 (Microsoft & UIUC).'], size=20, bullet=False)
textbox(bp, 1.7, 5.55, 8.6, 5.4, [
    ('Handlers: ', 'engineers build a workflow per alert type that collects diagnostic data from logs, traces and other sources.'),
    ('LLM diagnosis: ', 'data is summarised, similar past incidents are retrieved, and GPT-4 with chain-of-thought predicts the root-cause category with an explanation.'),
    ('Result: ', '653 Microsoft incidents, Micro-F1 0.766 vs 0.103 for a fine-tuned model.'),
], size=26)
badge(bp, 11.75, 2.8, '+'); heading(bp, 12.95, 2.97, 7.6, 'What AION Adds')
textbox(bp, 11.75, 3.95, 8.6, 7.0, [
    ('Where it stops: ', 'an explained root-cause category; no culprit commit, no fix, no release control.'),
    ('Commit-level cause: ', 'ranks suspect commits with git blame, function scope, dependencies and deployment timing.'),
    ('Grounded diagnosis: ', 'every claim must cite an evidence ID.'),
    ('Validated fix: ', 'patch + regression test, checked by tests, staging and request replay.'),
    ('Human gate: ', 'deployment only after approval of the exact validated commit.'),
], size=26)
set_notes(bp, '[50 s] Our base paper is RCACopilot from Microsoft, published at EuroSys 2024. It collects incident-specific diagnostic data with handlers, retrieves similar past incidents and uses GPT-4 to predict and explain the root-cause category, reaching a Micro-F1 of 0.766 on 653 real incidents. It stops at the explanation. AION keeps its key idea, giving the LLM a curated context, and extends it to the faulty commit, a validated fix and a human-approved deployment.')

# ---------------------------------------------------------------- new: UML design
ud = new_slide('System Design (UML)')
card(ud, 1.2, 2.35, 9.55, 8.8); card(ud, 11.25, 2.35, 9.55, 8.8)
heading(ud, 1.7, 2.6, 8.6, 'State Machine: Incident Life Cycle')
picture_fit(ud, f'{DIAG}/f510.png', 1.6, 3.3, 8.75, 7.1)
textbox(ud, 1.7, 10.45, 8.6, 0.55, ['No automated path to deployment: only a human can approve.'], size=18, bullet=False, align=2)
heading(ud, 11.75, 2.6, 8.6, 'Sequence: One Incident End to End')
picture_fit(ud, f'{DIAG}/f58.png', 11.65, 3.3, 8.75, 7.1)
textbox(ud, 11.75, 10.45, 8.6, 0.55, ['Logs → detection → correlation → LLM → validation → approval → deploy.'], size=18, bullet=False, align=2)
set_notes(ud, '[40 s] Left: the incident life cycle is a finite-state machine. Every status change is checked; there is no edge from awaiting approval to deploying, so production can only be changed after a human approves. Right: the sequence for one incident, from the first error logs to the verified fix. The full set of DFD, ER and UML diagrams is in Chapter 5 of the report.')

# ---------------------------------------------------------------- new: implementation
im = new_slide('Implementation & Tech Stack')
card(im, 1.2, 2.35, 9.55, 8.8); card(im, 11.25, 2.35, 9.55, 8.8)
badge(im, 1.7, 2.8, '01'); heading(im, 2.9, 2.97, 7.6, 'Technology Stack')
textbox(im, 1.7, 4.0, 8.6, 7.0, [
    ('Backend: ', 'Python 3.10, FastAPI, SQLAlchemy, SQLite (WAL)'),
    ('Dashboard: ', 'React.js + Vite'),
    ('AI layer: ', 'Claude API or local LLM (Ollama, qwen2.5-coder:7b); rule-based fallback'),
    ('Code & CI: ', 'Git CLI (blame, worktrees, fast-forward), pytest, httpx'),
    ('Hardware: ', 'existing laptop with RTX 3050 (6 GB) for the local model'),
], size=26)
badge(im, 11.75, 2.8, '02'); heading(im, 12.95, 2.97, 7.6, 'Prototype Status')
textbox(im, 11.75, 4.0, 8.6, 7.0, [
    ('Complete loop working: ', 'logs → incident → RCA → patch → validation → approval → deploy → verify.'),
    ('Size: ', 'about 7.1 KLOC, covered by 44 automated tests.'),
    ('Live demo: ', 'approval gate reached about 4 s after the first errors; deploy + verify about 2 s.'),
    ('Audit trail: ', 'every automated and human action recorded.'),
    ('Cost: ', '≈ ₹2,500 (optional Claude API); runs on owned hardware.'),
], size=26)
set_notes(im, '[40 s] The prototype is built in Python with FastAPI and SQLite, with a React dashboard. The AI layer works with the Claude API, with a local model through Ollama, or with a rule-based fallback. The complete loop already runs: about 7.1 thousand lines, 44 automated tests, and in a live demo an injected fault reached the approval gate in about four seconds.')

# ---------------------------------------------------------------- new: results
rs = new_slide('Results (Preliminary Evaluation)')
card(rs, 1.2, 2.35, 11.9, 8.8); card(rs, 13.5, 2.35, 7.3, 8.8)
heading(rs, 1.7, 2.6, 11.0, 'Four seeded scenarios with known answers')
rows = [('Measure', 'Rule-based', 'Local LLM (7B)'),
        ('Detection correct (no false positive)', '4/4', '4/4'),
        ('True culprit ranked first', '3/3', '3/3'),
        ('Diagnosis names the culprit', '3/3', '2/3'),
        ('AI patches passing validation', '–', '0/6'),
        ('Reached approval gate / correctly silent', '4/4', '3/4'),
        ('Incorrect patches reaching the gate', '0', '0'),
        ('Mean time per incident', '≈ 5 s', '≈ 100 s')]
gt = rs.shapes.add_table(len(rows), 3, Inches(1.7), Inches(3.45), Inches(10.9), Inches(7.2)).table
gt.columns[0].width = Inches(6.3); gt.columns[1].width = Inches(2.1); gt.columns[2].width = Inches(2.5)
for i, row in enumerate(rows):
    for j, txt in enumerate(row):
        c = gt.cell(i, j); c.text = txt
        para = c.text_frame.paragraphs[0]; para.alignment = 1 if j == 0 else 2
        r = para.runs[0]; r.font.size = Pt(21); r.font.bold = (i == 0)
        c.margin_left = c.margin_right = Inches(0.12)
        if i == 0:
            c.fill.solid(); c.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
            r.font.color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
        else:
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xF4, 0xF4, 0xF6) if i % 2 else RGBColor(0xFF, 0xFF, 0xFF)
            r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
heading(rs, 14.0, 2.6, 6.5, 'Key Findings')
textbox(rs, 14.0, 3.5, 6.4, 7.4, [
    'Detection and commit ranking are accurate and deterministic.',
    'A small local model explains failures well but cannot yet write correct fixes.',
    'Every wrong AI patch was stopped by validation; the revert fallback rescued 2 incidents.',
    'Next: stronger models (Claude) and more scenarios.',
], size=23)
set_notes(rs, '[50 s] We evaluated four seeded scenarios: three faulty releases and one harmless release that checks for false positives. Detection was correct in all four with no false alarm, and the true culprit was ranked first in all three faulty cases. The local 7B model named the culprit in two of three, but none of its six patches passed validation; every wrong patch was stopped automatically and never reached the approval gate. The evaluation is small; Semester II will add stronger models and more scenarios.')

# ---------------------------------------------------------------- conclusion: add future work
cs = orig[12]
for sh in list(cs.shapes):
    if sh.name.startswith('Shape') or (sh.has_text_frame and sh.text_frame.text.strip() in ('Detect', 'Diagnose', 'Fix', 'Validate', 'Approve', 'Resolve')):
        sh._element.getparent().remove(sh._element)
find_text(cs, 'Conclusion').text_frame.paragraphs[0].runs[0].text = 'Conclusion & Future Work'
heading(cs, 1.75, 7.45, 18.0, 'Future Work (Semester II)')
textbox(cs, 1.75, 8.25, 18.3, 2.8, [
    'Evaluate stronger models (Claude) on more scenarios and services; repeated runs.',
    'Authentication and role-based approval, container sandbox, secret redaction before prompting.',
    'GitHub Actions / pull-request integration, metrics-based detection and automatic rollback.',
], size=23)

# ---------------------------------------------------------------- math model: match the code
for sh in orig[11].shapes:
    if sh.has_text_frame:
        for para in sh.text_frame.paragraphs:
            for r in para.runs:
                if 'fail-to-pass' in r.text:
                    r.text = r.text.replace('fail-to-pass ∧ ', '').replace('fail‑to‑pass ∧ ', '')
                    print('math fixed:', r.text)

# ---------------------------------------------------------------- order, drop, notes
NOTES = {
    0: '[15 s] Good morning. We are Group 42: Aditya Bheke, Harshal Bhogawade and Malhar Bhoi, guided by Dr. Yogesh Bahendwar, with non-financial industry support from Source Tech, Pune. Our project is AION, Autonomous Incident Observation and Navigation.',
    1: '[40 s] When a production service fails, engineers search thousands of log lines, find the change that caused it, write and test a fix and deploy it, using separate tools and under pressure. AION connects all of these steps in one auditable workflow, and a human still approves every production deployment.',
    2: '[35 s] Our problem statement: an AI-powered platform that detects incidents from application logs, traces them to the responsible commit, uses LLMs for an evidence-based diagnosis and a candidate fix, validates the fix automatically, and deploys only after explicit human approval. Inputs are logs, Git history and deployments; outputs are the report, ranked suspects, a validated patch and a verified deployment.',
    5: '[35 s] Four motivations: resolution is slow and manual; one fault produces thousands of identical log lines; the tools are fragmented; and fully automatic AI fixes are unsafe without validation and a human decision.',
    6: '[35 s] Our objectives fall into four groups: detection and correlation, AI diagnosis and documentation, validated remediation, and safe deployment with an audit trail.',
    3: '[45 s] We reviewed 33 publications in four areas: log analysis, AIOps and incident management, root-cause and change analysis, and LLM-based program repair. This table shows representative recent work and its limitations; the full survey is in our review paper.',
    4: '[35 s] The pattern is clear: research detects anomalies, diagnoses incidents or repairs benchmark bugs, but each stage stops at its own boundary. No reviewed work goes from a production log to a validated fix with a controlled release. That is the gap AION fills.',
    7: '[45 s] The methodology has nine steps: collect and normalise logs, deduplicate and detect spikes, correlate with Git and deployments, root-cause analysis with an LLM, generate a patch, validate it, wait for human approval, deploy and verify, and resolve with an audit record. If validation fails, there is a bounded repair loop and then a revert of the suspect commit.',
    8: '[50 s] This is the architecture. The production service sends JSON logs. AION deduplicates them into signatures, detects a spike, ranks suspect commits from Git, builds an evidence pack for the LLM, generates a patch, validates it in staging, and stops at the human approval gate. Only after approval does the deployer fast-forward production and verify recovery.',
    11: '[45 s] Formally: a signature is a hash of the error type, stack frames and masked message. An incident opens when the current count reaches at least m and at least rho times the baseline. Each commit gets a weighted score; the top one is the probable cause. A patch is deployable only if validation passes, a human approves, and the approved SHA equals the patch SHA.',
    12: '[30 s] To conclude: AION turns an error spike into an evidence-cited diagnosis, a ranked suspect commit and a validated fix, and only a human can release it. In Semester II we will evaluate stronger models, add security hardening, and integrate with real CI/CD. Thank you; we welcome your questions.',
    13: 'Reference slide: not presented; available during Q&A.',
    14: 'Reference slide: not presented; available during Q&A.',
}
for i, txt in NOTES.items():
    set_notes(orig[i], txt)

new = list(prs.slides)[15:]          # base paper, UML, implementation, results
bp_s, ud_s, im_s, rs_s = new
order = [orig[0], orig[1], orig[2], orig[5], orig[6], orig[3], bp_s, orig[4], orig[7], orig[8], orig[11],
         ud_s, im_s, rs_s, orig[12], orig[13], orig[14]]
drop = [orig[9], orig[10]]           # second architecture view and module list: kept in the report

sldIdLst = prs.slides._sldIdLst
id_of = {}
for sldId in list(sldIdLst):
    id_of[prs.part.related_part(sldId.get(qn('r:id')))] = sldId
for s in drop:
    sid = id_of[s.part]
    prs.part.drop_rel(sid.get(qn('r:id')))
    sldIdLst.remove(sid)
for sid in list(sldIdLst): sldIdLst.remove(sid)
for s in order: sldIdLst.append(id_of[s.part])

prs.save(OUT)
print('saved', OUT, 'slides:', len(prs.slides))
