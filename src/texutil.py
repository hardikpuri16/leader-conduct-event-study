"""LaTeX escaping shared by s59 (tables) and s70 (paper). Main .venv.

tex(s) escapes LaTeX specials and maps every non-ASCII character the paper uses; any other non-ASCII character
raises, so nothing reaches pdflatex unhandled.
"""
import re

UNI = {"−": r"\textminus{}", "–": "--", "—": "---", "×": r"$\times$", "κ": r"$\kappa$", "±": r"$\pm$",
       "≥": r"$\geq$", "≤": r"$\leq$", "“": "``", "”": "''", "‘": "`", "’": "'", "…": r"\ldots{}", "²": r"\textsuperscript{2}",
       "§": r"\S{}", "é": r"\'e", "ö": r"\"o", "ü": r"\"u", "ä": r"\"a", "Å": r"\AA{}", "ø": r"{\o}", " ": "~",
       "β": r"$\beta$", "γ": r"$\gamma$", "α": r"$\alpha$", "ε": r"$\varepsilon$", "|": r"$|$", "→": r"$\rightarrow$"}
SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
           "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}"}


def tex(s):
    out = []
    for ch in str(s):
        if ch in SPECIAL:
            out.append(SPECIAL[ch])
        elif ch in UNI:
            out.append(UNI[ch])
        elif ord(ch) > 127:
            raise ValueError(f"no LaTeX mapping for {ch!r} (U+{ord(ch):04X}) in: {s!r}")
        else:
            out.append(ch)
    return re.sub(r'"([^"]*)"', r"``\1''", "".join(out))  # straight double quotes -> TeX quotes


assert tex("−0.62% & κ_1") == r"\textminus{}0.62\% \& $\kappa$\_1"  # self-check
assert tex('a "b" c') == "a ``b'' c"
