"""PDF outline: Visits > visit > forms, and Forms > form > visits.

This is the dual bookmarking of the CDISC SDTM Metadata Submission Guidelines
v2.0 (section 3.2): one tree by chronology, one by CRF form. The second tree
was "Domains" in v1.0; v2.0 renamed it "Forms" because a form is not an SDTM
domain. Forms that belong to no visit go last, under "Running Records".

Everything is built from data already in memory. The old rerun handler read the
same config workbook three times (once per bookmark section plus once for the
page map) and re-globbed and re-parsed every spec JSON on top of that.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from pypdf import PdfReader, PdfWriter, generic
from pypdf.generic import Fit

from .constants import (
    ANNOTATION_FORM,
    DEFAULT_PDF_AUTHOR,
    FORM_PREFIX,
    PDF_KEYWORDS,
)
from .logging_utils import get_logger

logger = get_logger()

# SDTM-MSG v2.0 section 3.2: pages independent of visits go last, under this name.
RUNNING_RECORDS = "Running Records"


def _collapse(writer: PdfWriter, bookmark) -> None:
    """Set /Count to 0 so the node renders collapsed in a viewer."""
    node = (bookmark if bookmark is not None else writer.get_outline_root()).get_object()
    node[generic.NameObject("/Count")] = generic.NumberObject(0)


# `/XYZ null null null` is "Inherit Zoom": the viewer keeps the reader's
# current magnification when following a bookmark. The FDA Study Data
# Technical Conformance Guide asks for this; `/Fit` would re-zoom every jump
# to fit the whole page, which makes annotations unreadable on a dense CRF.
INHERIT_ZOOM = Fit.xyz(left=None, top=None, zoom=None)


def _add(writer: PdfWriter, title: str, page: int, parent=None):
    return writer.add_outline_item(
        title=str(title),
        page_number=max(0, int(page)),
        parent=parent,
        color=None,
        bold=False,
        italic=False,
        fit=INHERIT_ZOOM,
    )


def form_page_map(coordinates: pd.DataFrame) -> dict[str, int]:
    """Form OID -> 0-based page of its first appearance."""
    banners = coordinates[coordinates["ANNOTATION_TYPE"] == ANNOTATION_FORM]
    if banners.empty:
        # Workbooks written before form rows existed: fall back to the banner
        # text convention they were produced with.
        banners = coordinates[
            coordinates["ITM_TEXT"].str.startswith(FORM_PREFIX.rstrip(), na=False)
        ]
    banners = banners[banners["DS_OID"].astype(str) != ""]
    if banners.empty:
        return {}
    first = banners.groupby("DS_OID")["PAGE_NO"].min()
    return {str(oid): max(0, int(page) - 1) for oid, page in first.items()}


def form_titles(coordinates: pd.DataFrame, visit_matrix: pd.DataFrame) -> dict[str, str]:
    """Form OID -> the title a reader knows it by."""
    titles: dict[str, str] = {}
    for _, row in coordinates.iterrows():
        oid, name = str(row.get("DS_OID") or ""), str(row.get("DS_NAME") or "").strip()
        if oid and name:
            titles.setdefault(oid, name)
    if visit_matrix is not None and not visit_matrix.empty:
        for oid, name in zip(visit_matrix["DS_OID"].astype(str), visit_matrix["FORM"].astype(str)):
            titles.setdefault(oid, name)
    return titles


def form_visits(pages: dict[str, int], visit_matrix: pd.DataFrame) -> list[tuple[str, list[str]]]:
    """(visit, its forms in CRF order), in visit order, then Running Records.

    Only forms found in the PDF are listed: a bookmark for a form with no page
    would have to point at the wrong one.
    """
    visits: list[tuple[str, list[str]]] = []
    scheduled: set[str] = set()
    if visit_matrix is not None and not visit_matrix.empty:
        ordered = visit_matrix.sort_values("VISITNUM", kind="stable")
        for visit_name, rows in ordered.groupby("VISIT", sort=False):
            oids = [oid for oid in dict.fromkeys(rows["DS_OID"].astype(str)) if oid in pages]
            scheduled.update(oids)
            if oids:
                visits.append((str(visit_name), sorted(oids, key=pages.__getitem__)))
        missing = sorted(set(ordered["DS_OID"].astype(str)) - set(pages))
        if missing:
            logger.warning("No page found for %d scheduled form(s), so no bookmark: %s",
                           len(missing), ", ".join(missing[:5]))
        running = sorted((oid for oid in pages if oid not in scheduled), key=pages.__getitem__)
        if running:
            visits.append((RUNNING_RECORDS, running))
    return visits


def add_outline(
    source_pdf: Path,
    output_pdf: Path,
    coordinates: pd.DataFrame,
    visit_matrix: pd.DataFrame,
    study_name: str,
    author: str = "",
) -> Path:
    """Write `source_pdf` back out to `output_pdf` with the full outline."""
    reader = PdfReader(str(source_pdf))
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    writer.add_metadata(
        {
            "/Author": author or DEFAULT_PDF_AUTHOR,
            "/Keywords": PDF_KEYWORDS,
            "/Subject": study_name,
            "/Title": f"SDTM Annotated CRF: {study_name}",
        }
    )

    pages = form_page_map(coordinates)
    titles = form_titles(coordinates, visit_matrix)
    visits = form_visits(pages, visit_matrix)
    _add_visit_bookmarks(writer, pages, titles, visits)
    _add_form_bookmarks(writer, pages, titles, visits)

    with open(output_pdf, "wb") as handle:
        writer.write(handle)
    logger.info("Outline written to %s", Path(output_pdf).name)
    return Path(output_pdf)


def _add_visit_bookmarks(writer: PdfWriter, pages, titles, visits) -> None:
    """By chronology: each visit and the forms collected at it."""
    if not visits:
        logger.info("No visit matrix; skipping visit bookmarks")
        return
    parent = _add(writer, "Visits", pages[visits[0][1][0]])
    _collapse(writer, parent)
    for visit_name, oids in visits:
        node = _add(writer, visit_name, pages[oids[0]], parent)
        _collapse(writer, node)
        for oid in oids:
            _add(writer, titles.get(oid, oid), pages[oid], node)
    logger.info("Added %d visit bookmark(s)", len(visits))


def _add_form_bookmarks(writer: PdfWriter, pages, titles, visits) -> None:
    """By form, alphabetically: each form and the visits it is collected at."""
    if not pages:
        logger.info("No forms found on the pages; skipping form bookmarks")
        return
    parent = _add(writer, "Forms", min(pages.values()))
    _collapse(writer, parent)
    for oid in sorted(pages, key=lambda o: (titles.get(o, o).casefold(), pages[o])):
        node = _add(writer, titles.get(oid, oid), pages[oid], parent)
        _collapse(writer, node)
        for visit_name, oids in visits:
            if oid in oids:
                _add(writer, visit_name, pages[oid], node)
    logger.info("Added %d form bookmark(s)", len(pages))
