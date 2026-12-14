"""Write the internal guide's name into every guide-name field of the filled work book.

Usage: python add_guide_name.py IN.docx OUT.docx
"""
import copy
import shutil
import sys
import tempfile
import zipfile

from lxml import etree

GUIDE = "Dr. Yogesh Bahendwar"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def text(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


def name_below(p):
    """Insert a copy of paragraph p (same indent/alignment) holding the guide's name, not bold."""
    new = copy.deepcopy(p)
    runs = new.findall(W + "r")
    for r in runs[1:]:
        new.remove(r)
    r = runs[0]
    for c in list(r):
        if c.tag != W + "rPr":
            r.remove(c)
    rpr = r.find(W + "rPr")
    if rpr is not None:
        for tag in ("b", "bCs"):
            for e in rpr.findall(W + tag):
                rpr.remove(e)
    t = etree.SubElement(r, W + "t")
    t.text = GUIDE
    p.addnext(new)


src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as z:
    xml = z.read("word/document.xml")
root = etree.fromstring(xml)
counts = {"deliverables": 0, "sem1_sheet": 0, "competition": 0, "summary": 0}
for p in list(root.iter(W + "p")):
    s = text(p)
    if s == "Name of Internal Guide":
        name_below(p); counts["deliverables"] += 1
    elif s == "Internal Guide":
        name_below(p); counts["sem1_sheet"] += 1
    elif s == "Internal GuideProject coordinatorHOD":
        name_below(p); counts["competition"] += 1
    elif "[Name of Guide]" in s.replace("[Name of Guide]", "[Name of Guide]"):
        ts = [t for t in p.iter(W + "t")]
        for i, t in enumerate(ts):
            if t.text == "[Name":
                t.text = f"({GUIDE})"
                for later in ts[i + 1:]:
                    later.text = ""
                counts["summary"] += 1
                break
print(counts)
assert counts == {"deliverables": 7, "sem1_sheet": 1, "competition": 1, "summary": 1}, counts

tmp = tempfile.mktemp(suffix=".docx")
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        zout.writestr(item, data)
shutil.move(tmp, dst)
