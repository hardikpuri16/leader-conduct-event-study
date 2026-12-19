"""Step 5.4: export paper/draft.md to paper/draft.docx, the Word copy of paper/paper.pdf (PHASE5_PLAN 5.4; rewritten
2026-12-19 for the journal-style draft and the research-paper-writing skill, GUIDE §5d). Main .venv.

Reads the same Markdown as s70_build_tex.py (see its docstring). Word settings: Times New Roman 12, justified,
1.5 spacing, first-line indent 0.5 in, 0 pt before and after; headings 13/12 pt bold black; abstract 11 pt indented
both sides; title page without a page number, page numbers bottom centre; tables 10 pt with booktabs-style rules
(no vertical lines), notes 9 pt; figures and tables in the text after their first mention, wide tables (the
PDF's landscape pages) in landscape sections of their own; figures from the PNGs; the equation rendered with matplotlib's
mathtext. python-docx cannot write Word footnotes, so footnotes become numbered notes before the references.
Self-check at the end: headings, figures, tables, rows and notes in the .docx match the Markdown, and no Markdown
markup is left in the text. Run s59, s60 and s70 first.
Usage (from src/): ../.venv/bin/python s61_export_docx.py
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT/"paper"
INLINE = re.compile(r"(\*[^*\n]+\*|\[\^\w+\])")

md = (PAPER/"draft.md").read_text()
_, front, body = md.split("---\n", 2)
meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
notes = {m.group(1): m.group(2) for b in blocks if (m := re.match(r"\[\^(\w+)\]: (.+)$", b, re.S))}
blocks = [b for b in blocks if not re.match(r"\[\^\w+\]: ", b)]
order = []  # footnote keys in order of first reference


def runs(par, text, size=None, italic=False):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("[^"):
            order.append(tok[2:-1])
            r = par.add_run(str(len(order))); r.font.superscript = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            r = par.add_run(tok); r.italic = italic or None
        if size:
            r.font.size = Pt(size)


def para(doc, text="", size=None, align=None, indent=True, spacing=1.5, italic=False):
    p = doc.add_paragraph()
    f = p.paragraph_format
    f.first_line_indent = Inches(0.5) if indent else Inches(0)
    f.line_spacing, f.space_before, f.space_after = spacing, Pt(0), Pt(0)
    if align is not None:
        p.alignment = align
    runs(p, text, size, italic)
    return p


def heading(doc, text, level):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(12), Pt(6)
    return h


def rule(cell, side, sz):
    """Booktabs-style horizontal rule on one side of a cell (sz in eighths of a point)."""
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders"); tcPr.append(borders)
    el = OxmlElement(f"w:{side}")
    el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:color"), "000000")
    borders.append(el)


def table(doc, name):
    lines = (PAPER/"tables"/f"{name}.md").read_text().splitlines()
    para(doc, lines[0].strip("*"), size=12, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=1.0)
    raw = [l.strip()[1:-1].split("|") for l in lines if l.startswith("|") and not l.startswith("|---")]
    rows = [[c[1:].rstrip() if c.startswith(" ") else c.rstrip() for c in r] for r in raw]
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = 1
    for i, row in enumerate(rows):
        panel = row[0].startswith("**") and all(v == "" for v in row[1:])
        if panel:
            cell = t.cell(i, 0).merge(t.cell(i, len(row) - 1))
            cell.text = ""; runs(cell.paragraphs[0], row[0].strip("*"), size=10, italic=True)
        for j, v in enumerate(row):
            if panel:
                break
            cell = t.cell(i, j); cell.text = ""
            p = cell.paragraphs[0]
            if j == 0 and v.startswith("  "):
                p.paragraph_format.left_indent = Inches(0.15)
            if j > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or "(" in v else WD_ALIGN_PARAGRAPH.RIGHT
            runs(p, v.strip(), size=10)
        for j in range(len(row)):
            if i == 0:
                rule(t.cell(i, j), "top", 12); rule(t.cell(i, j), "bottom", 6)
            if i == len(rows) - 1:
                rule(t.cell(i, j), "bottom", 12)
    note = [l for l in lines[1:] if l and not l.startswith("|")]
    for n in note:
        p = para(doc, "", size=9, indent=False, spacing=1.0)
        p.paragraph_format.space_before = Pt(4)
        runs(p, n, size=9)
    return len(rows)


def equation(doc, latex, n):
    plt.rcParams["mathtext.fontset"] = "stix"
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${latex}$", fontsize=12)
    png = PAPER/"figures"/f"eq{n}.png"
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.02, transparent=True); plt.close(fig)
    p = para(doc, "", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.add_run().add_picture(str(png), height=Pt(14))
    p.add_run(f"  ({n})")


def new_section(doc, landscape):
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    s.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    s.page_width, s.page_height = (Inches(11), Inches(8.5)) if landscape else (Inches(8.5), Inches(11))
    s.different_first_page_header_footer = False  # only the title page goes without a page number


def page_number(section):
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, text in [("begin", None), (None, "PAGE"), ("end", None)]:
        r = p.add_run()
        if kind:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        r._r.append(el)


def setup(doc):
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name, size in [("Title", 17), ("Heading 1", 13), ("Heading 2", 12)]:
        s = doc.styles[name]
        s.font.name, s.font.size, s.font.bold, s.font.italic = "Times New Roman", Pt(size), True, False
        s.font.color.rgb = RGBColor(0, 0, 0)
        rf = s.element.rPr.rFonts
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(a), None)
        rf.set(qn("w:ascii"), "Times New Roman"); rf.set(qn("w:hAnsi"), "Times New Roman")
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if name == "Title" else WD_ALIGN_PARAGRAPH.LEFT
    bdr = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))  # the default Title style has a blue underline
    if bdr is not None:
        doc.styles["Title"].element.pPr.remove(bdr)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
        setattr(sec, side, Inches(1))
    sec.different_first_page_header_footer = True
    page_number(sec)


if __name__ == "__main__":
    doc = Document()
    setup(doc)

    # title page
    for _ in range(3):
        para(doc, indent=False)
    doc.add_heading(meta["title"] + "*", level=0)
    for text in [meta["author"], "This version: " + meta["date"]]:
        para(doc, text, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    para(doc, indent=False)
    p = para(doc, "", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False); r = p.add_run("Abstract"); r.bold = True
    r.font.size = Pt(11)
    abstract = blocks[blocks.index("## Abstract") + 1]
    for text in [abstract, "*Keywords:* " + meta["keywords"], "*JEL classification:* " + meta["jel"]]:
        p = para(doc, text, size=11, indent=False, spacing=1.15)
        p.paragraph_format.left_indent = p.paragraph_format.right_indent = Inches(0.5)
        p.paragraph_format.space_after = Pt(6)
    para(doc, indent=False)
    para(doc, "* " + meta["thanks"], size=10, indent=False, spacing=1.0)
    doc.add_page_break()

    n_eq, n_fig, part, i = 0, 0, "body", blocks.index("## Abstract") + 2
    n_rows, first_after_heading = {}, False
    while i < len(blocks):
        b = blocks[i]
        if b.startswith("## "):
            h = b[3:]
            if h == "References":
                doc.add_page_break(); heading(doc, "Notes", 1)
                for k, key in enumerate(order, 1):
                    para(doc, f"{k}. " + notes[key], size=10, indent=False, spacing=1.0).paragraph_format.space_after = Pt(4)
                doc.add_page_break(); heading(doc, "References", 1); part = "refs"
            else:
                if h.startswith("Appendix"):
                    doc.add_page_break(); part = "appendix"
                heading(doc, h, 1)
            first_after_heading = True
        elif b.startswith("### "):
            heading(doc, b[4:], 2); first_after_heading = True
        elif b.startswith("$$"):
            n_eq += 1; equation(doc, b[2:-2].strip(), n_eq)
        elif m := re.match(r"!\[(Figure \d+: .+)\]\((.+)\)$", b):
            n_fig += 1
            para(doc, m.group(1), align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=1.0).paragraph_format.space_before = Pt(12)
            doc.add_picture(str(PAPER/m.group(2)))  # natural size (300 dpi): chart text prints at 9-10 pt
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            para(doc, "*Note:* " + blocks[i + 1][6:], size=10, indent=False, spacing=1.0).paragraph_format.space_after = Pt(12)
            i += 1
        elif m := re.match(r"\{\{(\w+)\}\}$", b):
            wide = "sidewaystable" in (PAPER/"tables"/f"{m.group(1)}.tex").read_text()
            if wide:  # same tables as the PDF's landscape pages: a landscape section of their own
                new_section(doc, landscape=True)
            else:
                para(doc, indent=False, spacing=1.0)
            n_rows[m.group(1)] = table(doc, m.group(1))
            if wide:
                new_section(doc, landscape=False)
            else:
                para(doc, indent=False, spacing=1.0)
        elif part == "refs":
            p = para(doc, b, indent=False, spacing=1.0)
            p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)
            p.paragraph_format.space_after = Pt(8)
        else:
            para(doc, b, indent=not first_after_heading)
            first_after_heading = False
        i += 1
    out = PAPER/"draft.docx"
    doc.save(out)

    # self-check: read the file back
    d2 = Document(out)
    heads_md = [b for b in blocks if re.match(r"#{2,3} ", b) and b != "## Abstract"]
    heads_dx = [p for p in d2.paragraphs if p.style.name.startswith(("Heading", "Title"))]
    assert len(heads_dx) == len(heads_md) + 1 + 1, (len(heads_dx), len(heads_md))  # + title + Notes
    assert n_fig == 2 and n_eq == 1 and len(d2.inline_shapes) == n_fig + n_eq, "figures and equation"
    tabs = re.findall(r"\{\{(\w+)\}\}", body)
    assert len(d2.tables) == len(tabs) and [len(t.rows) for t in d2.tables] == [n_rows[t] for t in tabs]
    assert [s.different_first_page_header_footer for s in d2.sections] == [True] + [False] * (len(d2.sections) - 1)
    wide = [t for t in tabs if "sidewaystable" in (PAPER/"tables"/f"{t}.tex").read_text()]
    assert sum(bool(s.orientation) for s in d2.sections) == len(wide), "one landscape section per wide table"
    assert sorted(order) == sorted(notes) and len(order) == len(set(order)), "footnotes"
    text = "\n".join(p.text for p in d2.paragraphs) + "\n".join(c.text for t in d2.tables for r in t.rows for c in r.cells)
    for left in ["**", "[^", "{{", "$$", "](", "\\"]:
        assert left not in text, f"markup left in the Word text: {left!r}"
    for probe in ["−0.62%", "p = 0.169", "Holm", "Webb, M. D. (2023)", "Table 1: Sample Construction", meta["author"]]:
        assert probe in text, probe
    words = len("\n".join(p.text for p in d2.paragraphs).split())
    print(f"wrote {out.relative_to(ROOT)}: {len(heads_dx)} headings, {n_fig} figures, {n_eq} equation, {len(d2.tables)} "
          f"tables, {len(order)} notes, about {words:,} words outside tables")
