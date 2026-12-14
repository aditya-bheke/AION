"""Adds the project coordinator and HOD names to the filled AION work book.

Run after add_guide_name.py:
    python3 -I add_hod_coordinator.py IN.docx OUT.docx

* Competition page: the name line under "Internal Guide / Project coordinator /
  HOD" gets "Dr. Amruta Chitari" and "Dr. Pankaj Agarkar" in the other two
  columns (the HOD name is right-aligned so it fits before the margin).
* Review Summary I-IV: "Dr. Pankaj Agarkar" under "Head of Department".
"""
import copy, sys, zipfile
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
COORD, HOD = "Dr. Amruta Chitari", "Dr. Pankaj Agarkar"

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
root = etree.fromstring(zin.read("word/document.xml"))
text = lambda p: "".join(t.text or "" for t in p.iter(W + "t"))
ps = list(root.iter(W + "p"))
done = {"competition": 0, "summary": 0}

def run(txt=None, tab=False):
    r = etree.Element(W + "r")
    rpr = etree.SubElement(r, W + "rPr"); sz = etree.SubElement(rpr, W + "sz"); sz.set(W + "val", "24")
    if tab: etree.SubElement(r, W + "tab")
    if txt: t = etree.SubElement(r, W + "t"); t.text = txt
    return r

for i, p in enumerate(ps):
    txt = text(p)
    if txt == "Internal GuideProject coordinatorHOD":
        names = ps[i + 1]
        assert text(names) == "Dr. Yogesh Bahendwar", text(names)
        tabs = names.find(W + "pPr").find(W + "tabs")
        last = tabs.findall(W + "tab")[-1]          # the 8021 stop used by "HOD"
        last.set(W + "val", "right"); last.set(W + "pos", "9200")
        names.append(run(COORD, tab=True)); names.append(run(HOD, tab=True))
        done["competition"] += 1
    elif txt == "Head of Department" and i > 0 and text(ps[i - 1]).startswith("Signature of GuidePRC"):
        new = copy.deepcopy(p)
        for r in new.findall(W + "r"): new.remove(r)
        ppr = new.find(W + "pPr"); sp = ppr.find(W + "spacing")
        if sp is not None: sp.set(W + "before", "60")
        new.append(run(HOD)); p.addnext(new)
        done["summary"] += 1

assert done == {"competition": 1, "summary": 1}, done
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) \
            if item.filename == "word/document.xml" else zin.read(item.filename)
        zout.writestr(item, data)
print("ok", done)
