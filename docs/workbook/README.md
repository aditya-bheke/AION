# AION Project Work Book (2026-27)

**To print:** `AION_Work_Book_PRINT.pdf` contains the work book (73 pages), an Annexure IX divider and the corrected synopsis as the copy of the project proposal (18 pages).

The department's Project Work Book template, with the student entries filled in for AION:
- Group ID: 42.
- Project Syndicate: names, roles and phone numbers.
- Project title, domain and internal guide.
- External guide and sponsorship from the Source Tech letter (15 Oct 2026): Mr. Gokul Subhash Ghate, Technical Lead; non-financial technical support.
- Undertaking by students: college name, academic year 2026-27, project title and student names.
- Student names in both internal evaluation summary sheets.
- Planned milestones in the 12-week project schedule.

Left blank on purpose, to be filled by hand: Exam Nos., meeting dates, every reviewer or guide field (marks, Yes/No, remarks, signatures), and the contest/publication records.

Layout fixes (`fix_layout.py`), applied on top of the template's own design:
- The template drew a separate rectangle on every page as a "border". It didn't match the margins, so text overlapped it on most pages. These rectangles are replaced by a real page border 24 pt from the paper edge, which can't collide with text.
- Bottom margins below 1500 twips are raised so body text no longer runs into the footer.
- The Review I, III and IV score-sheet headings now fit above their tables. The leftover grey graphic over the Review III table (page 29) is removed.
- On the contents page, the "37" page number is moved onto the Annexure IX row.
- Page 3 field spacing is evened out.

Rebuild: `python3 fill_workbook.py <template.docx> filled.docx && python3 fix_layout.py filled.docx laid_out.docx && python3 add_guide_name.py laid_out.docx guided.docx && python3 add_hod_coordinator.py guided.docx AION_Project_Work_Book.docx` (needs python-docx and lxml).

`add_guide_name.py` writes the internal guide's name (Dr. Yogesh Bahendwar) under every "Name of Internal Guide" / "Internal Guide" field (Semesters I and II) and into "[Name of Guide]". It changes printed pages 15, 18, 21, 22, 23, 27, 30, 33, 36 and 37 only; `../exam/FINAL/5_Work_Book_REPRINT_pages.pdf` holds those pages (plus synopsis page 18) for reprinting.

`add_hod_coordinator.py` adds the project coordinator (Dr. Amruta Chitari) and HOD (Dr. Pankaj Agarkar) on printed page 23 (competition page) and the HOD under "Head of Department" on printed page 37 (Review Summary I–IV).
