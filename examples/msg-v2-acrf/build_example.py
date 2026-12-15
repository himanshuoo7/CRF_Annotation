"""Build a small example annotated CRF that follows the CDISC SDTM Metadata
Submission Guidelines v2.0 (SDTM-MSG), and the blank CRF it started from.

    pip install pymupdf pymupdf-fonts pikepdf
    python build_example.py

The study is fictional and the annotations are written by hand below: this is
a worked example of the conventions, not output of the annotation engine.
"""

from __future__ import annotations

from pathlib import Path

import pikepdf
import pymupdf

HERE = Path(__file__).parent
STUDY = "STUDY1"
WIDTH, HEIGHT = 612, 792
LEFT, RIGHT = 50, 562

# SDTM-MSG v2.0 section 3.1.2: the recommended colour sequence, colour-blind tested.
COLOURS = [(191, 255, 255), (255, 255, 150), (150, 255, 150), (255, 190, 155)]
NEUTRAL = (230, 230, 230)          # notes and marks that belong to no single domain
NOT_SUBMITTED = "[NOT SUBMITTED]"
RUNNING = "Running Records"

# An annotation is (text, domain). A leading "~" draws the dashed border MSG
# recommends for anything that is not itself a collected value.
ALL = ["Screening", "Baseline", "Week 4", "Week 8"]
FORMS = [
    dict(title="Demographics", visits=["Screening"],
         domains=[("DM", "Demographics"), ("DS", "Disposition")],
         rows=[
             ("Subject number", "[ _ _ _ - _ _ _ ]", [("SUBJID", "DM")]),
             ("Date informed consent signed", "DD-MMM-YYYY",
              [("RFICDTC", "DM"), ("DSSTDTC when DSDECOD = INFORMED CONSENT OBTAINED", "DS"),
               ("~DSCAT = PROTOCOL MILESTONE", "DS")]),
             ("Date of birth", "DD-MMM-YYYY", [("BRTHDTC", "DM")]),
             ("Sex", "( ) Male   ( ) Female", [("SEX", "DM")]),
             ("Ethnicity", "( ) Hispanic or Latino   ( ) Not Hispanic or Latino", [("ETHNIC", "DM")]),
             ("Race (tick one)", "( ) White   ( ) Black or African American   ( ) Asian   ( ) Other", [("RACE", "DM")]),
             ("If Other, specify", "____________________", [("RACEOTH in SUPPDM", "DM")]),
         ]),
    dict(title="Medical History", visits=["Screening"], domains=[("MH", "Medical History")],
         rows=[
             ("Any relevant medical history?", "( ) Yes   ( ) No", [(NOT_SUBMITTED, "")]),
             ("Condition or procedure", "____________________", [("MHTERM", "MH")]),
             ("Start date", "DD-MMM-YYYY", [("MHSTDTC", "MH")]),
             ("End date", "DD-MMM-YYYY", [("MHENDTC", "MH")]),
             ("Ongoing at screening?", "( ) Yes", [("MHENRTPT", "MH"), ("~MHENTPT = SCREENING", "MH")]),
         ]),
    dict(title="Vital Signs", visits=ALL, domains=[("VS", "Vital Signs")],
         rows=[
             ("Were vital signs collected?", "( ) Yes   ( ) No", [(NOT_SUBMITTED, "")]),
             ("Date of assessment", "DD-MMM-YYYY", [("VSDTC", "VS")]),
             ("Position", "( ) Sitting   ( ) Supine   ( ) Standing", [("VSPOS", "VS")]),
             ("Systolic blood pressure", "_____ mmHg", [("VSORRES / VSORRESU when VSTESTCD = SYSBP", "VS")]),
             ("Diastolic blood pressure", "_____ mmHg", [("VSORRES / VSORRESU when VSTESTCD = DIABP", "VS")]),
             ("Pulse rate", "_____ beats/min", [("VSORRES / VSORRESU when VSTESTCD = PULSE", "VS")]),
             ("Temperature", "_____ C", [("VSORRES / VSORRESU when VSTESTCD = TEMP", "VS")]),
         ]),
    dict(title="12-Lead ECG", visits=["Screening", "Week 8"], domains=[("EG", "ECG Test Results")],
         rows=[
             ("Was the ECG performed?", "( ) Yes   ( ) No", [("EGSTAT when EGTESTCD = EGALL", "EG")]),
             ("If No, reason not done", "____________________", [("EGREASND when EGTESTCD = EGALL", "EG")]),
             ("Date of ECG", "DD-MMM-YYYY", [("EGDTC", "EG")]),
             ("Mean heart rate", "_____ beats/min", [("EGORRES / EGORRESU when EGTESTCD = EGHRMN", "EG")]),
             ("Overall interpretation", "( ) Normal   ( ) Abnormal", [("EGORRES when EGTESTCD = INTP", "EG")]),
         ]),
    dict(title="Study Drug Administration", visits=["Baseline", "Week 4"], domains=[("EX", "Exposure")],
         rows=[
             ("Was study drug administered?", "( ) Yes   ( ) No", [(NOT_SUBMITTED, "")]),
             ("Date of dose", "DD-MMM-YYYY", [("EXSTDTC", "EX")]),
             ("Dose", "_____ mg", [("EXDOSE / EXDOSU", "EX")]),
             ("Route", "( ) Oral   ( ) Subcutaneous", [("EXROUTE", "EX")]),
         ]),
    dict(title="End of Study", visits=["Week 8"],
         domains=[("DM", "Demographics"), ("DS", "Disposition")],
         rows=[
             ("Date of completion or discontinuation", "DD-MMM-YYYY",
              [("DSSTDTC", "DS"), ("~DSCAT = DISPOSITION EVENT", "DS")]),
             ("Status (tick one)",
              "( ) Completed   ( ) Adverse event   ( ) Lost to follow-up   ( ) Death   ( ) Other",
              [("DSDECOD", "DS")]),
             ("If Other, specify", "____________________", [("DSTERM", "DS")]),
             ("If Death, date of death", "DD-MMM-YYYY", [("DTHDTC", "DM")]),
         ]),
    dict(title="Adverse Events", visits=[], domains=[("AE", "Adverse Events")],
         rows=[
             ("Any adverse events experienced?", "( ) Yes   ( ) No", [(NOT_SUBMITTED, "")]),
             ("AE number", "[ _ _ ]", [("AELNKID", "AE")]),
             ("Adverse event term", "____________________", [("AETERM", "AE")]),
             ("Start date", "DD-MMM-YYYY", [("AESTDTC", "AE")]),
             ("End date", "DD-MMM-YYYY", [("AEENDTC", "AE")]),
             ("Ongoing at end of study?", "( ) Yes", [("AEENRTPT", "AE"), ("~AEENTPT = END OF STUDY", "AE")]),
             ("Severity", "( ) Mild   ( ) Moderate   ( ) Severe", [("AESEV", "AE")]),
             ("Serious?", "( ) Yes   ( ) No", [("AESER", "AE")]),
             ("Related to study drug?", "( ) Yes   ( ) No", [("AEREL", "AE")]),
             ("Outcome", "( ) Recovered   ( ) Not recovered   ( ) Fatal", [("AEOUT", "AE")]),
         ]),
    dict(title="Concomitant Medications", visits=[], domains=[("CM", "Concomitant and Prior Medications")],
         rows=[
             ("Any medications taken?", "( ) Yes   ( ) No", [(NOT_SUBMITTED, "")]),
             ("Medication name", "____________________", [("CMTRT", "CM")]),
             ("Indication", "____________________", [("CMINDC", "CM")]),
             ("Dose and unit", "_____  ________", [("CMDOSE / CMDOSU", "CM")]),
             ("Start date", "DD-MMM-YYYY", [("CMSTDTC", "CM")]),
             ("End date", "DD-MMM-YYYY", [("CMENDTC", "CM")]),
             ("If given for an adverse event, AE number", "[ _ _ ]",
              [("CMLNKID", "CM"), ("~RELREC when CMLNKID = AELNKID", "")]),
         ]),
]


def rgb(colour):
    return tuple(v / 255 for v in colour)


REGULAR, BOLD = pymupdf.Font("notos"), pymupdf.Font("notosbo")


def write(page, x, y, text, size=10, bold=False, colour=(0, 0, 0)):
    font = BOLD if bold else REGULAR
    writer = pymupdf.TextWriter(page.rect, color=colour)
    writer.append((x, y), text, font=font, fontsize=size)
    writer.write_text(page)
    return font.text_length(text, fontsize=size)


def box(page, x, y, text, fill, bold=False, dashed=False, size=12):
    """One annotation: black 12-point text on the domain's colour."""
    width = (BOLD if bold else REGULAR).text_length(text, fontsize=size) + 8
    if x + width > RIGHT + 30:
        raise ValueError(f"{text!r} runs off the page")
    page.draw_rect((x, y, x + width, y + size + 5), color=(0, 0, 0), fill=rgb(fill), width=0.8,
                   dashes="[3 2] 0" if dashed else None)
    write(page, x + 4, y + size, text, size, bold)
    return x + width


def draw_form(page, form, number, total, annotate):
    write(page, LEFT, 46, f"{STUDY}  |  Case Report Form", 8, colour=(.35, .35, .35))
    write(page, LEFT, 84, form["title"], 17, bold=True)
    write(page, LEFT, 104, "Site  ______     Subject  ____________     Visit  ____________", 9)
    page.draw_line((LEFT, 112), (RIGHT, 112), color=(.5, .5, .5), width=.7)

    colours = {code: COLOURS[i] for i, (code, _) in enumerate(form["domains"])}
    if annotate:
        x = 220                                                       # above the title, clear of it
        for code, label in form["domains"]:
            x = box(page, x, 36, f"{code} ({label})", colours[code], bold=True) + 6

    y = 134
    for question, answer, notes in form["rows"]:
        write(page, LEFT, y, question, 10, bold=True)
        write(page, LEFT + 12, y + 16, answer, 9.5, colour=(.25, .25, .25))
        bottom = y + 16
        if annotate:
            x, line = 300, y - 11
            if REGULAR.text_length(answer, fontsize=9.5) > 230:       # long answer: keep clear of it
                line = y - 14
            for text, domain in notes:
                dashed = text.startswith("~") or text == NOT_SUBMITTED
                text = text.lstrip("~")
                width = REGULAR.text_length(text, fontsize=12) + 8
                start = min(x, RIGHT + 24 - width)
                if start < LEFT + 12 + BOLD.text_length(question, fontsize=10) and line < y + 2:
                    line = y + 22                                     # too wide to sit beside the question
                box(page, start, line, text, colours.get(domain, NEUTRAL), dashed=dashed)
                line += 20
            bottom = max(bottom, line - 4)
        else:                                                         # same layout on the blank CRF
            line = y - 11
            for text, _ in notes:
                width = REGULAR.text_length(text.lstrip("~"), fontsize=12) + 8
                start = min(300, RIGHT + 24 - width)
                if start < LEFT + 12 + BOLD.text_length(question, fontsize=10) and line < y + 2:
                    line = y + 22
                line += 20
            bottom = max(bottom, line - 4)
        y = bottom + 26

    write(page, LEFT, HEIGHT - 34, "Illustrative example for a fictional study. vajrra.ai", 7.5, colour=(.35, .35, .35))
    write(page, RIGHT - 60, HEIGHT - 34, f"Page {number} of {total}", 7.5, colour=(.35, .35, .35))


def schedule(forms):
    """(visit, forms in CRF order) by chronology; forms with no visit go last."""
    visits = [(v, [f for f in forms if v in f["visits"]]) for v in ALL]
    running = [f for f in forms if not f["visits"]]
    return visits + ([(RUNNING, running)] if running else [])


def dual_bookmarks(forms, page_of):
    """SDTM-MSG v2.0 section 3.2 as rows for PyMuPDF's set_toc."""
    inherit = {"kind": pymupdf.LINK_GOTO, "zoom": 0, "to": pymupdf.Point(0, 0), "collapse": True}
    rows = [[1, "Table of Contents", 1, inherit], [1, "Visits", page_of[schedule(forms)[0][1][0]["title"]], inherit]]
    for visit, items in schedule(forms):
        rows.append([2, visit, page_of[items[0]["title"]], inherit])
        rows += [[3, f["title"], page_of[f["title"]], inherit] for f in items]
    by_title = sorted(forms, key=lambda f: f["title"].casefold())
    rows.append([1, "Forms", page_of[by_title[0]["title"]], inherit])
    for f in by_title:
        rows.append([2, f["title"], page_of[f["title"]], inherit])
        rows += [[3, v, page_of[f["title"]], inherit] for v in (f["visits"] or [RUNNING])]
    return rows


def draw_contents(document, forms, page_of):
    """A printable table of contents whose entries are links."""
    page = document[0]
    write(page, LEFT, 60, f"{STUDY}  |  Annotated Case Report Form", 9, colour=(.35, .35, .35))
    write(page, LEFT, 92, "Table of Contents", 18, bold=True)
    y = 126

    def entry(title, target, indent):
        nonlocal y
        x = LEFT + indent
        end = x + write(page, x, y, title, 10, colour=(0, 0, .7))
        number = str(target)
        edge = RIGHT - REGULAR.text_length(number, fontsize=10)
        dots = int((edge - end - 10) / REGULAR.text_length(".", fontsize=10))
        write(page, end + 4, y, "." * max(dots, 0), 10, colour=(.6, .6, .6))
        write(page, edge, y, number, 10, colour=(0, 0, .7))
        page.insert_link({"kind": pymupdf.LINK_GOTO, "from": pymupdf.Rect(x, y - 10, RIGHT, y + 3),
                          "page": target - 1, "to": pymupdf.Point(0, 0), "zoom": 0})
        y += 14.5

    write(page, LEFT, y, "By visit", 12, bold=True); y += 18
    for visit, items in schedule(forms):
        write(page, LEFT + 8, y, visit, 10, bold=True); y += 14.5
        for f in items:
            entry(f["title"], page_of[f["title"]], 22)
    y += 10
    write(page, LEFT, y, "By form", 12, bold=True); y += 18
    for f in sorted(forms, key=lambda f: f["title"].casefold()):
        entry(f"{f['title']}  ({', '.join(f['visits']) or RUNNING})", page_of[f["title"]], 8)
    if y > HEIGHT - 40:
        raise ValueError("the table of contents needs a second page")


def build(annotate, path):
    first = 2 if annotate else 1
    page_of = {f["title"]: i for i, f in enumerate(FORMS, start=first)}
    total = len(FORMS) + first - 1
    with pymupdf.open() as document:
        for _ in range(total):
            document.new_page(width=WIDTH, height=HEIGHT)
        if annotate:
            draw_contents(document, FORMS, page_of)
            document.set_toc(dual_bookmarks(FORMS, page_of), collapse=1)
        else:
            document.set_toc([[1, f["title"], page_of[f["title"]]] for f in FORMS])
        for f in FORMS:
            draw_form(document[page_of[f["title"]] - 1], f, page_of[f["title"]], total, annotate)
        document.set_metadata({"title": f"{STUDY} {'Annotated' if annotate else 'Blank'} CRF (example)",
                               "author": "Vajrra", "subject": "Example annotated CRF following CDISC SDTM-MSG v2.0"})
        document.set_pagemode("UseOutlines")
        document.save(path, garbage=4, deflate=True)
    with pikepdf.open(path, allow_overwriting_input=True) as pdf:
        pdf.save(path, linearize=True)                                # Fast Web View, as the FDA asks


if __name__ == "__main__":
    build(True, HERE / "annotated-crf-example.pdf")
    build(False, HERE / "blank-crf-example.pdf")
    print("written")
