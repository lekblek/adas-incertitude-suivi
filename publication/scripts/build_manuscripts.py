"""Génère les manuscrits DOCX (FR, EN) : remplace {{clé}} par les valeurs des exports puis appelle pandoc.

Usage : python publication/scripts/build_manuscripts.py   (depuis la racine du dépôt)
Sortie : publication/manuscript/{fr/article-scientifique.docx, en/scientific-paper.docx}
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_values import tables, values
from pubdata import ROOT, load

PUB = ROOT / "publication"
SRC = PUB / "manuscript/src"
JOBS = {"fr": ("article-fr.md", PUB / "manuscript/fr/article-scientifique.docx"),
        "en": ("paper-en.md", PUB / "manuscript/en/scientific-paper.docx")}


def _figcap(m: re.Match) -> str:
    return "::: {custom-style=" + chr(34) + "Image Caption" + chr(34) + "}" + chr(10) + "**" + m.group(1) + "**" + m.group(2) + chr(10) + ":::"


def _tabcap(m: re.Match) -> str:
    return "Table: **" + m.group(1) + "**"


def render(text: str, vals: dict[str, str], tabs: dict[str, str]) -> str:
    def sub(m: re.Match) -> str:
        k = m.group(1)
        if k in tabs:
            return "\n\n" + tabs[k] + "\n\n"
        if k not in vals:
            raise KeyError(f"clé inconnue : {k}")
        return vals[k]

    text = re.sub(r"\{\{([A-Za-z0-9_]+)\}\}", sub, text)
    # légendes de figures : style « Image Caption », étiquette en gras
    text = re.sub(r"^\*((?:Figure|Fig\.) [A-Z]?\d+\.)(.*)\*\s*$", _figcap, text, flags=re.MULTILINE)
    text = re.sub(r"^: ((?:Tableau|Table) [A-Z]?\d+\.)", _tabcap, text, flags=re.MULTILINE)
    return text


def keep_tables_together(docx: Path) -> None:
    """Tableaux courts : lignes liées (keepNext) pour qu'un tableau ne soit pas coupé ; lignes insécables."""
    import zipfile
    zin = zipfile.ZipFile(docx)
    files = {n: zin.read(n) for n in zin.namelist()}
    zin.close()
    x = files["word/document.xml"].decode("utf-8")

    def fix_tbl(m: re.Match) -> str:
        t = m.group(0)
        rows = re.findall(r"<w:tr[ >].*?</w:tr>", t, flags=re.DOTALL)
        if len(rows) > 14:
            return t
        for r in rows[:-1]:
            r2 = re.sub(r'(<w:pStyle w:val="[^"]+"\s*/>)', lambda m: m.group(1) + "<w:keepNext/>", r)
            r2 = re.sub(r"<w:p>(?!<w:pPr>)", "<w:p><w:pPr><w:keepNext/></w:pPr>", r2)
            r2 = r2.replace("<w:p />", "<w:p><w:pPr><w:keepNext/></w:pPr></w:p>").replace("<w:p/>", "<w:p><w:pPr><w:keepNext/></w:pPr></w:p>")
            t = t.replace(r, r2, 1)
        return t

    x = re.sub(r"<w:tbl>.*?</w:tbl>", fix_tbl, x, flags=re.DOTALL)
    files["word/document.xml"] = x.encode("utf-8")
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)


def main() -> None:
    d = load()
    for lang, (src, out) in JOBS.items():
        text = (SRC / src).read_text(encoding="utf-8")
        other = "en" if lang == "fr" else "fr"
        # le résumé de l'autre langue est repris tel quel de sa source (équivalence garantie), avec SES valeurs
        sec_re = r"^# {h}[^\n]*\n.*?(?=^# )"
        h_self, h_other = ("Abstract", "Résumé") if lang == "fr" else ("Résumé", "Abstract")
        foreign_src = (SRC / JOBS[other][0]).read_text(encoding="utf-8")
        mf = re.search(sec_re.format(h=h_self), foreign_src, flags=re.MULTILINE | re.DOTALL)
        if mf:
            fsec = render(mf.group(0), values(d, other), tables(d, other))
            text = re.sub(sec_re.format(h=h_self), lambda _m: fsec, text, count=1, flags=re.MULTILINE | re.DOTALL)
        md = render(text, values(d, lang), tables(d, lang))
        tmp = SRC / f".build-{lang}.md"
        tmp.write_text(md, encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["pandoc", str(tmp), "-f", "markdown+tex_math_dollars+pipe_tables+implicit_figures", "-o", str(out),
               "--citeproc", "--bibliography", str(PUB / "bibliography/references.bib"),
               "--csl", str(PUB / "manuscript/templates/ieee.csl"),
               "--reference-doc", str(PUB / "manuscript/templates/reference.docx"),
               "--resource-path", str(SRC), *(["--lua-filter", str(PUB / "scripts/fr_typography.lua")] if lang == "fr" else []), "-M", "link-citations=true", "-M", "reference-section-title="]
        subprocess.run(cmd, check=True, cwd=SRC)
        tmp.unlink()
        keep_tables_together(out)
        print(lang, "->", out)


if __name__ == "__main__":
    main()
