"""Construit le modèle de styles Word (reference.docx) depuis le modèle par défaut de pandoc, sans Word.

Polices Times New Roman, A4, marges 2,5 cm, numéro de page en pied, filets de tableau horizontaux.
Usage : python publication/scripts/make_reference_docx.py
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "manuscript/templates/reference.docx"
FONT = "Times New Roman"
# id : (basedOn, next, taille pt, gras, italique, alignement, avant pt, après pt, interligne ligne)
STY = {
    "Normal": (None, None, 10.5, 0, 0, "both", 0, 4),
    "BodyText": ("Normal", "BodyText", 10.5, 0, 0, "both", 0, 5),
    "FirstParagraph": ("BodyText", "BodyText", 10.5, 0, 0, "both", 0, 5),
    "Compact": ("BodyText", None, 10.5, 0, 0, "left", 0, 2),
    "Title": ("Normal", "BodyText", 17, 1, 0, "center", 0, 8),
    "Subtitle": ("Normal", "BodyText", 12, 0, 1, "center", 0, 6),
    "Author": ("Normal", "BodyText", 11, 0, 0, "center", 0, 4),
    "Date": ("Normal", "BodyText", 10, 0, 1, "center", 0, 10),
    "AbstractTitle": ("Normal", "Abstract", 11, 1, 0, "left", 8, 3),
    "Abstract": ("Normal", "Abstract", 10, 0, 0, "both", 0, 4),
    "Heading1": ("Normal", "BodyText", 13, 1, 0, "left", 14, 5),
    "Heading2": ("Normal", "BodyText", 11.5, 1, 0, "left", 10, 4),
    "Heading3": ("Normal", "BodyText", 10.5, 1, 1, "left", 8, 3),
    "Heading4": ("Normal", "BodyText", 10.5, 0, 1, "left", 6, 2),
    "BlockText": ("BodyText", "BodyText", 10, 0, 1, "both", 0, 4),
    "Bibliography": ("Normal", None, 9.5, 0, 0, "left", 0, 2),
    "Caption": ("Normal", None, 9.5, 0, 0, "both", 4, 8),
    "TableCaption": ("Caption", None, 9.5, 0, 0, "both", 6, 4),
    "ImageCaption": ("Caption", None, 9.5, 0, 0, "both", 4, 8),
    "CaptionedFigure": ("Normal", None, 10, 0, 0, "center", 6, 2),
    "Figure": ("Normal", None, 10, 0, 0, "center", 6, 2),
    "FootnoteText": ("Normal", None, 9, 0, 0, "both", 0, 2),
}


def style_xml(sid: str, old: str) -> str:
    base, nxt, size, b, i, al, before, after = STY[sid]
    name = re.search(r'<w:name w:val="([^"]+)"', old).group(1)
    typ = re.search(r'w:type="([^"]+)"', old).group(1)
    attrs = ' w:default="1"' if 'w:default="1"' in old.split(">")[0] else ""
    keep = "<w:keepNext/><w:keepLines/>" if sid.startswith(("Heading", "Abstract")) or sid in ("Caption", "TableCaption", "Figure", "CaptionedFigure") else ""
    parts = [f'<w:style w:type="{typ}"{attrs} w:styleId="{sid}"><w:name w:val="{name}"/>']
    if base:
        parts.append(f'<w:basedOn w:val="{base}"/>')
    if nxt:
        parts.append(f'<w:next w:val="{nxt}"/>')
    parts.append("<w:qFormat/>")
    parts.append(f'<w:pPr>{keep}<w:spacing w:before="{int(before * 20)}" w:after="{int(after * 20)}" w:line="259" w:lineRule="auto"/>'
                 f'<w:jc w:val="{al}"/></w:pPr>')
    rpr = f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}" w:eastAsia="{FONT}"/>'
    rpr += "<w:b/>" if b else "<w:b w:val=\"0\"/>"
    rpr += "<w:i/>" if i else "<w:i w:val=\"0\"/>"
    rpr += f'<w:color w:val="000000"/><w:sz w:val="{int(size * 2)}"/><w:szCs w:val="{int(size * 2)}"/>'
    parts.append(f"<w:rPr>{rpr}</w:rPr></w:style>")
    return "".join(parts)


def main() -> None:
    tmp = Path(tempfile.mkdtemp()) / "default.docx"
    subprocess.run(["pandoc", "-o", str(tmp), "--print-default-data-file", "reference.docx"], check=True)
    zin = zipfile.ZipFile(tmp)
    files = {n: zin.read(n) for n in zin.namelist()}
    s = files["word/styles.xml"].decode("utf-8")
    for sid in STY:
        pat = re.compile(rf'<w:style [^>]*w:styleId="{sid}".*?</w:style>', re.DOTALL)
        m = pat.search(s)
        if m:
            s = s[:m.start()] + style_xml(sid, m.group(0)) + s[m.end():]
    # hyperliens : bleu foncé sans soulignement agressif ; style de tableau : filets horizontaux
    s = re.sub(r'(<w:style [^>]*w:styleId="Hyperlink".*?<w:rPr>).*?(</w:rPr>)', r'\1<w:color w:val="1F3A93"/>\2', s, flags=re.DOTALL)
    tbl = ('<w:style w:type="table" w:customStyle="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/>'
           '<w:qFormat/><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>'
           '<w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr><w:tblPr><w:tblBorders>'
           '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/><w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
           '<w:insideH w:val="single" w:sz="2" w:space="0" w:color="BBBBBB"/></w:tblBorders>'
           '<w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:tcBorders>'
           '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders></w:tcPr></w:tblStylePr></w:style>')
    s = re.sub(r'<w:style [^>]*w:styleId="Table".*?</w:style>', lambda _m: tbl, s, count=1, flags=re.DOTALL)
    # blocs de code : police à chasse fixe, alignement à gauche, sans justification
    mono = "Consolas"
    code = ('<w:style w:type="paragraph" w:customStyle="1" w:styleId="SourceCode"><w:name w:val="Source Code"/>'
            '<w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepLines/><w:spacing w:before="60" w:after="60" w:line="240" '
            'w:lineRule="auto"/><w:jc w:val="left"/></w:pPr><w:rPr>'
            f'<w:rFonts w:ascii="{mono}" w:hAnsi="{mono}" w:cs="{mono}"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr></w:style>')
    s = re.sub(r'<w:style [^>]*w:styleId="SourceCode".*?</w:style>', "", s, flags=re.DOTALL)
    s = s.replace("</w:styles>", code + "</w:styles>")
    s = re.sub(r'(<w:style [^>]*w:styleId="VerbatimChar".*?<w:rPr>).*?(</w:rPr>)',
               rf'\1<w:rFonts w:ascii="{mono}" w:hAnsi="{mono}" w:cs="{mono}"/><w:sz w:val="17"/>\2', s, flags=re.DOTALL)
    files["word/styles.xml"] = s.encode("utf-8")
    # page A4, marges 2,5 cm, pied de page avec numéro
    d = files["word/document.xml"].decode("utf-8")
    sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter1"/><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1418" w:right="1418" w:bottom="1418" w:left="1418" w:header="709" w:footer="709" w:gutter="0"/></w:sectPr>')
    if "<w:sectPr" in d:
        d = re.sub(r"<w:sectPr.*?</w:sectPr>", lambda _m: sect, d, flags=re.DOTALL)
    else:
        d = d.replace("</w:body>", sect + "</w:body>")
    if "xmlns:r=" not in d.split(">")[1] + d[:600]:
        d = d.replace("<w:document ", '<w:document xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    files["word/document.xml"] = d.encode("utf-8")
    footer = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}"/><w:sz w:val="18"/></w:rPr>'
              '<w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
              '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:t>1</w:t></w:r>'
              '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    files["word/footer1.xml"] = footer.encode("utf-8")
    rels = files["word/_rels/document.xml.rels"].decode("utf-8")
    rels = rels.replace("</Relationships>", '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
    files["word/_rels/document.xml.rels"] = rels.encode("utf-8")
    ct = files["[Content_Types].xml"].decode("utf-8")
    ct = ct.replace("</Types>", '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    files["[Content_Types].xml"] = ct.encode("utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)
    print("reference.docx écrit :", OUT)


if __name__ == "__main__":
    main()
