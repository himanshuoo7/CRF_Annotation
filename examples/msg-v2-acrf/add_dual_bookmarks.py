"""Add SDTM-MSG v2.0 dual bookmarks to an annotated CRF.

    pip install pymupdf
    python add_dual_bookmarks.py acrf.pdf forms.csv

forms.csv has one row per form: its name, its page, then one column per visit
in schedule order, marked x where the form is collected. A form with no x is
a running record.
"""

import csv
import sys

import pymupdf

pdf_path, csv_path = sys.argv[1:3]
with open(csv_path, newline="", encoding="utf-8-sig") as handle:
    rows = list(csv.DictReader(handle))
forms = sorted(((r["form"], int(r["page"]), r) for r in rows), key=lambda f: f[1])
visits = []
for visit in list(rows[0])[2:]:
    items = [f for f in forms if (f[2][visit] or "").strip()]
    if items:
        visits.append((visit, items))
running = [f for f in forms if not any(f in items for _, items in visits)]
if running:
    visits.append(("Running Records", running))

inherit_zoom = {"kind": pymupdf.LINK_GOTO, "zoom": 0, "to": pymupdf.Point(0, 0)}
toc = [[1, "Visits", visits[0][1][0][1], inherit_zoom]]
for visit, items in visits:
    toc.append([2, visit, items[0][1], inherit_zoom])
    toc += [[3, name, page, inherit_zoom] for name, page, _ in items]
toc.append([1, "Forms", forms[0][1], inherit_zoom])
for form in sorted(forms, key=lambda f: f[0].casefold()):
    toc.append([2, form[0], form[1], inherit_zoom])
    for visit, items in visits:
        if form in items:
            toc.append([3, visit, form[1], inherit_zoom])

document = pymupdf.open(pdf_path)
document.set_toc(toc)
document.set_pagemode("UseOutlines")
document.save(pdf_path.replace(".pdf", "_bookmarked.pdf"), garbage=3, deflate=True)
print(f"{len(visits)} visit and {len(forms)} form bookmarks written")
