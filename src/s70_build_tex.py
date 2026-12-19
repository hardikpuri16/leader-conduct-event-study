"""Step 5.5: build paper/paper.tex and paper/paper.pdf from paper/draft.md (style: research-paper-writing skill, the
look of the LaTeX reference papers: 12 pt Computer Modern, 1.5 spacing, 1 in margins, figures and tables at the end).
Main .venv; needs pdflatex (TinyTeX). Uses only packages installed here (no setspace, titlesec, caption, natbib).

Markdown it reads (draft.md is the source; s60 checks its numbers, s61 turns the same file into Word):
  front matter between the first two '---' lines (title, author, date, thanks, keywords, jel); '## Abstract';
  '## N. Title' and '### N.M Title' headings (numbers are written by hand, so cross-references match in every format);
  paragraphs; *italic*; footnotes [^key] with '[^key]: text' blocks; '$$ ... $$' display equations (numbered);
  '## References' (one entry per paragraph); '![Figure N: Title](figures/X.png)' plus a 'Note:' paragraph (the PDF
  uses figures/X.pdf) and '{{T1}}' lines (tables/T1.tex from s59), each placed in the text after the paragraph that
  first mentions it; LaTeX floats them to the top or bottom of that page or the next.
Self-checks: every character maps to LaTeX (texutil.tex raises otherwise); footnote references and definitions match;
every Table/Figure/Section/Appendix cross-reference in the text exists; tables and figures are numbered in order of
first mention and placed after it; figure and table files exist; pdflatex runs
without errors or undefined references; overfull boxes are listed.
Usage (from src/): ../.venv/bin/python s70_build_tex.py
"""
import re
import subprocess
import sys
from pathlib import Path

from texutil import tex

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT/"paper"
md = (PAPER/"draft.md").read_text()

# --- parse ---
_, front, body = md.split("---\n", 2)
meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
assert set(meta) == {"title", "author", "date", "thanks", "keywords", "jel"}, meta.keys()
blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
notes = {m.group(1): m.group(2) for b in blocks if (m := re.match(r"\[\^(\w+)\]: (.+)$", b, re.S))}
blocks = [b for b in blocks if not re.match(r"\[\^\w+\]: ", b)]
refs = re.findall(r"\[\^(\w+)\](?!:)", body)
assert sorted(refs) == sorted(notes) and len(set(refs)) == len(refs), (refs, list(notes))

INLINE = re.compile(r"(\*[^*\n]+\*|\[\^\w+\])")


def inline(s):
    out = []
    for tok in INLINE.split(s):
        if not tok:
            continue
        if tok.startswith("[^"):
            out.append(r"\footnote{" + inline(notes[tok[2:-1]]) + "}")
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            out.append(r"\emph{" + tex(tok[1:-1]) + "}")
        else:
            out.append(tex(tok))
    return "".join(out)


# --- cross-reference check ---
text = "\n".join(b for b in blocks if not b.startswith(("#", "![", "{{")))
heads = [b for b in blocks if b.startswith("#")]
secs = {m.group(1) for h in heads if (m := re.match(r"#+ (\d+(?:\.\d+)?)\.? ", h))}
apps = {m.group(1) for h in heads if (m := re.match(r"## Appendix ([A-Z])\.", h))}
figs = {m.group(1) for b in blocks if (m := re.match(r"!\[Figure (\d+): ", b))}
tabs = set()
for b in blocks:
    if m := re.match(r"\{\{(\w+)\}\}$", b):
        first = (PAPER/"tables"/f"{m.group(1)}.tex").read_text()
        tabs.add(re.search(r"\\normalsize Table (A?\d+):", first).group(1))
for kind, pat, have in [("Section", r"Sections? (\d+(?:\.\d+)?)(?: and (\d+(?:\.\d+)?))?", secs),
                        ("Table", r"Tables? (A?\d+)", tabs), ("Figure", r"Figures? (\d+)", figs),
                        ("Appendix", r"Appendix ([A-Z])\b", apps)]:
    for m in re.finditer(pat, text):
        for g in filter(None, m.groups()):
            assert g in have, f"{kind} {g} is cited but does not exist (have {sorted(have)})"
assert tabs == {str(i) for i in range(1, 10)} | {"A1", "A2", "A3"}, tabs
assert figs == {"1", "2"}, figs
cited = {g for m in re.finditer(r"Tables? (A?\d+)", text) for g in m.groups() if g}
# numbered in order of first mention, and each placed after its first mention
pos = {}  # label -> index of its block
for k, b in enumerate(blocks):
    if m := re.match(r"!\[Figure (\d+): ", b):
        pos["Figure " + m.group(1)] = k
    elif m := re.match(r"\{\{(\w+)\}\}$", b):
        pos["Table " + re.search(r"\\normalsize Table (A?\d+):", (PAPER/"tables"/f"{m.group(1)}.tex").read_text()).group(1)] = k
first = {}
for k, b in enumerate(blocks):
    if not b.startswith(("#", "![", "{{", "Note: ")):
        for m in re.finditer(r"(Table|Figure)s? (A?\d+)(?: and (A?\d+))?", b):
            for g in filter(None, m.groups()[1:]):
                first.setdefault(f"{m.group(1)} {g}", k)
for kind, n in [("Table", 9), ("Figure", 2)]:
    seq = sorted((first[f"{kind} {i}"], i) for i in range(1, n + 1))
    assert [i for _, i in seq] == list(range(1, n + 1)), f"{kind}s are not numbered in order of first mention: {seq}"
for lab, k in pos.items():
    assert first[lab] < k, f"{lab} is placed before its first mention"
uncited = (tabs - cited) | {f"Figure {f}" for f in figs - {g for m in re.finditer(r"Figures? (\d+)", text) for g in m.groups() if g}}
assert not uncited, f"never cited in the text: {uncited}"

# --- LaTeX ---
PRE = r"""\documentclass[12pt,letterpaper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{textcomp}
\usepackage[letterpaper,margin=1in]{geometry}
\usepackage{amsmath}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{rotating}
\usepackage[colorlinks=true,linkcolor=blue,citecolor=blue,urlcolor=blue,pdfauthor={@AUTHOR@},pdftitle={@TITLE@}]{hyperref}
\linespread{1.241}% one-and-a-half spacing at 12 pt (what setspace's \onehalfspacing sets)
\setlength{\parindent}{1.5em}
\makeatletter
\renewcommand\section{\@startsection{section}{1}{\z@}{-3.25ex \@plus -1ex \@minus -.2ex}{1.5ex \@plus .2ex}{\normalfont\large\bfseries}}
\renewcommand\subsection{\@startsection{subsection}{2}{\z@}{-3.25ex \@plus -1ex \@minus -.2ex}{1ex \@plus .2ex}{\normalfont\normalsize\bfseries}}
\let\orig@footnotetext\@footnotetext
\renewcommand\@footnotetext[1]{\orig@footnotetext{\linespread{1}\selectfont #1}}% single-spaced footnotes
\makeatother
\setlength{\footnotesep}{10pt}
\renewcommand{\floatpagefraction}{0.5}
\renewcommand{\topfraction}{0.85}
\renewcommand{\bottomfraction}{0.6}
\renewcommand{\textfraction}{0.12}
\setcounter{topnumber}{2}
\begin{document}
"""
out = [PRE.replace("@AUTHOR@", tex(meta["author"])).replace("@TITLE@", tex(meta["title"]))]
out += [r"\begin{titlepage}", r"\centering", r"\vspace*{0.6in}",
        r"\renewcommand{\thefootnote}{\fnsymbol{footnote}}", r"{\LARGE " + tex(meta["title"]) + r"\footnote[1]{" + inline(meta["thanks"]) + r"}\par}", r"\vspace{0.35in}",
        r"{\large " + tex(meta["author"]) + r"\par}", r"\vspace{0.15in}",
        r"{\large This version: " + tex(meta["date"]) + r"\par}", r"\vspace{0.5in}"]
abstract = blocks[blocks.index("## Abstract") + 1]
out += [r"{\small\linespread{1.1}\selectfont", r"\begin{minipage}{0.86\textwidth}", r"\centerline{\textbf{Abstract}}\medskip",
        r"\noindent " + inline(abstract), r"\par\bigskip\noindent\textit{Keywords:} " + tex(meta["keywords"]),
        r"\par\smallskip\noindent\textit{JEL classification:} " + tex(meta["jel"]), r"\end{minipage}\par}",
        r"\end{titlepage}", r"\renewcommand{\thefootnote}{\arabic{footnote}}", r"\setcounter{footnote}{0}", r"\setcounter{page}{1}"]

part, n_eq, i = "body", 0, blocks.index("## Abstract") + 2
while i < len(blocks):
    b = blocks[i]
    if b.startswith("## "):
        h = b[3:]
        if h == "References":
            out += [r"\clearpage", r"\section*{References}", r"\pdfbookmark[1]{References}{refs}", r"\begingroup\linespread{1}\selectfont"]
            part = "refs"
        elif h in ("Figures", "Tables"):
            out += ([r"\endgroup"] if part == "refs" else []) + [r"\clearpage", r"\pdfbookmark[1]{" + h + "}{" + h.lower() + "}"]
            part = h.lower()
        else:
            if h.startswith("Appendix"):
                out.append(r"\clearpage")
                if part == "refs":
                    out.append(r"\endgroup")
                part = "appendix"
            num, _, title = h.partition(" ") if re.match(r"\d+\.", h) else ("", "", h)
            label = (num.rstrip(".") + r"\quad " if num else "") + tex(title)
            out += [r"\section*{" + label + "}", r"\pdfbookmark[1]{" + tex(h) + "}{s" + str(i) + "}"]
    elif b.startswith("### "):
        num, _, title = b[4:].partition(" ")
        out += [r"\subsection*{" + num + r"\quad " + tex(title) + "}", r"\pdfbookmark[2]{" + tex(b[4:]) + "}{s" + str(i) + "}"]
    elif b.startswith("$$"):
        assert b.endswith("$$"), b
        n_eq += 1
        out += [r"\begin{equation}", b[2:-2].strip(), r"\end{equation}"]
    elif m := re.match(r"!\[(Figure \d+): (.+)\]\((.+)\.png\)$", b):
        note = blocks[i + 1]
        assert note.startswith("Note: "), note[:40]
        pdf = PAPER/f"{m.group(3)}.pdf"
        assert pdf.exists(), pdf
        out += [r"\begin{figure}[tbp]", r"\centering\linespread{1}\selectfont", r"{\normalsize " + m.group(1) + ": " +
                tex(m.group(2)) + r"}\par\medskip", r"\includegraphics{" + m.group(3) + ".pdf}",  # natural size: drawn at print size
                r"\par\medskip", r"\begin{minipage}{\textwidth}\footnotesize\textit{Note:} " + inline(note[6:]) +
                r"\end{minipage}", r"\end{figure}"]
        i += 1
    elif m := re.match(r"\{\{(\w+)\}\}$", b):
        out.append(r"\input{tables/" + m.group(1) + "}")
    elif part == "refs":
        out.append(r"\noindent\hangindent=1.5em\hangafter=1 " + inline(b) + r"\par\smallskip")
    else:
        assert not b.startswith(("- ", "* ", "1. ")), f"bullet or list in running text: {b[:50]}"
        out.append(inline(b) + "\n")
    i += 1
out.append(r"\end{document}")
assert n_eq == 1
(PAPER/"paper.tex").write_text("\n".join(out) + "\n")

# --- compile twice (bookmarks), then check the log ---
for _ in range(2):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"], cwd=PAPER,
                       capture_output=True, text=True)
log = (PAPER/"paper.log").read_text(errors="replace")
if r.returncode or "\n! " in log:
    print(log[log.find("\n! "):][:1500]); sys.exit(1)
bad = re.findall(r"LaTeX Warning: (?:Reference|Citation).*undefined", log)
assert not bad, bad
over = re.findall(r"Overfull \\hbox \((\d+\.\d+)pt too wide\)[^\n]*lines? (\d+)", log)
big = [(float(w), ln) for w, ln in over if float(w) > 1]
pages = re.search(r"Output written on paper\.pdf \((\d+) pages", log).group(1)
for f in ("aux", "out", "log", "toc"):
    (PAPER/f"paper.{f}").unlink(missing_ok=True)
print(f"paper.pdf: {pages} pages; {len(refs)} footnotes; {n_eq} equation; overfull boxes > 1pt: {big or 'none'}")
sys.exit(1 if big else 0)
