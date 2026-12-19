# Gaps between draft.md and finance-paper conventions

The universal rules are in [WRITING_GUIDE.md](WRITING_GUIDE.md) (§ numbers refer to it). This file covers only this draft. Status as of 2026-12-19, after the full rewrite (the earlier version is in `archive/2026-12-19_before_rewrite/`).

## Done in the rewrite

1. **Abstract**: one paragraph, 144 words (was about 260 in two).
2. **No bullets** in running text. The four discovery routes, the hypotheses, the severity scale and the limits are now prose. `s70_build_tex.py` refuses to build if a bullet returns.
3. **Tension paragraph** in the introduction: why the effect could be zero.
4. **Voice**: first person singular ("I find"), since there is one author.
5. **Related work** folded into three contribution paragraphs in the introduction. §2 now holds only the channels and the hypotheses.
6. **Conclusion** added (§7). Limits cut to four points in §6.2, and the full list moved to Appendix B.
7. **Results sections are titled by idea** ("Does conduct news move prices?", "Is losing the leader what investors price?"). The H and S codes stay in the tables.
8. **Tables** in journal style (Style A): "Table N: Title" above, booktabs rules, panels, numbered columns and p-values in parentheses in Table 4, a self-contained note below each, 10 pt. Readable labels replace code names. Wide tables go on landscape pages. Robustness tables are Appendix A1–A3.
9. **Figures** use the reference papers' look (`src/paper.mplstyle`): end labels, one 95% band, legend below, chart text in the paper's body font (Latin Modern in the PDF, Times New Roman in Word) at table-text size, drawn at print size. They are numbered in order of first mention.
10. **Title page**: "This version", keywords, JEL codes (G14, G34, M14), and a thanks footnote with the AI-use disclosure and the CRSP licence note.
11. **Typography**: §5b/§5c in the PDF (12 pt Latin Modern, 1.5 spacing, 1 in margins, 10 pt footnotes and tables, black text with blue links), §5d in Word.

## Still open (needs you)

- **Further literature.** The earlier gap list suggested adding Fich & Shivdasani, Karpoff et al. (misconduct) and Barber & Odean or Da, Engelberg & Gao (attention). None was added, because each citation must first be checked against its source. Run `/ars-citation-check` on candidates before adding them.
- **Bounds in the abstract.** The text gives intervals for H1 (§6.2), H5 (§5.5) and S2 (§5.6), but the abstract states the nulls without bounds.
- **No significance stars.** The tables report exact p-values, so stars would add nothing. Add them only if a journal asks.
- **Word copy**: python-docx cannot write real footnotes, so the four footnotes appear as numbered notes before the references. The PDF is the version to send.

## Rebuild

```bash
cd src && ../.venv/bin/python s59_tables.py && ../.venv/bin/python s60_check_draft.py && ../.venv/bin/python s70_build_tex.py && ../.venv/bin/python s61_export_docx.py
```
