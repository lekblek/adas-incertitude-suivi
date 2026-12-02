"""Vérifie chaque référence candidate contre Crossref (DOI) ou arXiv, et GÉNÈRE le .bib depuis les métadonnées
récupérées (jamais depuis la mémoire). Une entrée dont le premier auteur ou un mot du titre ne correspond pas
est marquée MISMATCH et exclue du .bib.

Usage : python publication/scripts/verify_references.py
Sorties : publication/bibliography/references.bib, references-verification.md, references-raw.json
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "bibliography"
UA = "research-reference-verifier/1.0 (academic use)"

# clé, identifiant ("doi:" ou "arxiv:"), premier auteur attendu (nom de famille), mot attendu du titre, rôle dans l'article
CANDIDATES = [
    ("bewley2016", "doi:10.1109/ICIP.2016.7533003", "Bewley", "tracking", "suivi en ligne, Kalman (SORT)"),
    ("wojke2017", "doi:10.1109/ICIP.2017.8296962", "Wojke", "tracking", "Deep SORT"),
    ("revach2022", "doi:10.1109/TSP.2022.3158588", "Revach", "KalmanNet", "filtre de Kalman guidé par réseau"),
    ("klein2022", "doi:10.1109/ICASSP43922.2022.9746732", "Klein", "Uncertainty", "incertitude du filtrage guidé par les données"),
    ("ulreich2024", "doi:10.1109/SDF63218.2024.10773809", "Ulreich", "Uncertainty", "bruit de mesure adaptatif en suivi 3D"),
    ("luiten2021", "doi:10.1007/s11263-020-01375-2", "Luiten", "HOTA", "métrique HOTA"),
    ("geiger2012", "doi:10.1109/CVPR.2012.6248074", "Geiger", "autonomous", "jeu KITTI"),
    ("ren2017", "doi:10.1109/TPAMI.2016.2577031", "Ren", "Faster", "détecteur Faster R-CNN"),
    ("lin2014", "doi:10.1007/978-3-319-10602-1_48", "Lin", "COCO", "jeu COCO (pré-entraînement du détecteur)"),
    ("kalman1960", "doi:10.1115/1.3662552", "Kalman", "Linear", "filtre de Kalman"),
    ("kuhn1955", "doi:10.1002/nav.3800020109", "Kuhn", "Hungarian", "affectation hongroise"),
    ("ristani2016", "doi:10.1007/978-3-319-48881-3_2", "Ristani", "Performance", "IDF1"),
    ("bernardin2008", "doi:10.1155/2008/246309", "Bernardin", "Multiple", "CLEAR MOT"),
    ("nix1994", "doi:10.1109/ICNN.1994.374138", "Nix", "variance", "réseau estimant moyenne et variance"),
    ("mehra1970", "doi:10.1109/TAC.1970.1099422", "Mehra", "identification", "estimation adaptative des bruits"),
    ("gneiting2007", "doi:10.1198/016214506000001437", "Gneiting", "Scoring", "règles de score propres (NLL)"),
    ("efron1979", "doi:10.1214/aos/1176344552", "Efron", "Bootstrap", "bootstrap"),
    ("dollar2012", "doi:10.1109/TPAMI.2011.155", "Doll", "Pedestrian", "détection de piétons"),
    ("kendall2017", "arxiv:1703.04977", "Kendall", "uncertainties", "incertitude aléatoire apprise"),
    ("guo2017", "arxiv:1706.04599", "Guo", "Calibration", "calibration des réseaux"),
    ("haarnoja2016", "arxiv:1605.07148", "Haarnoja", "Backprop", "filtre de Kalman différentiable"),
    ("kingma2015", "arxiv:1412.6980", "Kingma", "Adam", "optimiseur Adam"),
    ("paszke2019", "arxiv:1912.01703", "Paszke", "PyTorch", "PyTorch"),
    ("zhang2022", "arxiv:2110.06864", "Zhang", "ByteTrack", "ByteTrack"),
    ("cao2023", "arxiv:2203.14360", "Cao", "Observation", "OC-SORT"),
    ("weng2020", "arxiv:1907.03961", "Weng", "3D", "AB3DMOT (base Kalman 3D)"),
    ("chiu2021", "arxiv:2001.05673", "Chiu", "Probabilistic", "suivi 3D probabiliste"),
]


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"échec de récupération : {url}")


def crossref(doi: str) -> dict:
    m = json.loads(_get("https://api.crossref.org/works/" + urllib.parse.quote(doi)))["message"]
    authors = [(a.get("family", ""), a.get("given", "")) for a in m.get("author", [])]
    year = None
    for k in ("published-print", "published-online", "published", "issued"):
        if m.get(k, {}).get("date-parts", [[None]])[0][0]:
            year = m[k]["date-parts"][0][0]
            break
    return {"source": "Crossref", "doi": m.get("DOI", doi), "title": " ".join((m.get("title") or [""])[0].split()),
            "authors": authors, "year": year, "type": m.get("type", ""),
            "container": (m.get("container-title") or [""])[0], "volume": m.get("volume", ""),
            "issue": m.get("issue", ""), "pages": m.get("page", ""), "publisher": m.get("publisher", ""),
            "url": m.get("URL", "")}


def arxiv(aid: str) -> dict:
    x = _get("https://export.arxiv.org/api/query?id_list=" + aid)
    ns = {"a": "http://www.w3.org/2005/Atom", "ar": "http://arxiv.org/schemas/atom"}
    e = ET.fromstring(x).find("a:entry", ns)
    if e is None or e.find("a:title", ns) is None:
        raise RuntimeError(f"arXiv introuvable : {aid}")
    authors = []
    for a in e.findall("a:author", ns):
        parts = a.find("a:name", ns).text.split()
        authors.append((parts[-1], " ".join(parts[:-1])))
    doi_el = e.find("ar:doi", ns)
    jr = e.find("ar:journal_ref", ns)
    return {"source": "arXiv", "doi": doi_el.text if doi_el is not None else "", "arxiv": aid,
            "title": " ".join(e.find("a:title", ns).text.split()), "authors": authors,
            "year": int(e.find("a:published", ns).text[:4]), "type": "preprint",
            "container": "", "journal_ref": jr.text if jr is not None else "",
            "url": "https://arxiv.org/abs/" + aid}


def bibtex(key: str, d: dict) -> str:
    au = " and ".join(f"{f}, {g}" if g else f for f, g in d["authors"])
    title = d["title"].replace("&", r"\&")
    if d["type"] == "preprint":
        return (f"@misc{{{key},\n  author = {{{au}}},\n  title = {{{{{title}}}}},\n  year = {{{d['year']}}},\n"
                f"  eprint = {{{d['arxiv']}}},\n  archivePrefix = {{arXiv}},\n  note = {{Prépublication (non évaluée par les pairs à la date de la source arXiv)}},\n"
                f"  url = {{{d['url']}}}\n}}\n")
    kind = "article" if d["type"] == "journal-article" else "inproceedings"
    cont = "journal" if kind == "article" else "booktitle"
    fields = [f"  author = {{{au}}}", f"  title = {{{{{title}}}}}", f"  {cont} = {{{d['container']}}}",
              f"  year = {{{d['year']}}}"]
    for k in ("volume", "pages"):
        if d.get(k):
            fields.append(f"  {k} = {{{d[k]}}}")
    if kind == "article" and d.get("issue"):
        fields.append(f"  number = {{{d['issue']}}}")
    fields.append(f"  doi = {{{d['doi']}}}")
    return f"@{kind}{{{key},\n" + ",\n".join(fields) + "\n}\n"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    raw, bib, rows = {}, [], []
    for key, ident, surname, word, role in CANDIDATES:
        kind, val = ident.split(":", 1)
        try:
            d = crossref(val) if kind == "doi" else arxiv(val)
        except Exception as e:  # noqa: BLE001
            rows.append((key, ident, "ÉCHEC", str(e), role))
            continue
        raw[key] = d
        first = d["authors"][0][0] if d["authors"] else ""
        ok_a = surname.lower() in first.lower() or first.lower() in surname.lower()
        ok_t = word.lower() in d["title"].lower()
        status = "VÉRIFIÉE" if ok_a and ok_t else "MISMATCH"
        if status == "VÉRIFIÉE":
            bib.append(bibtex(key, d))
        peer = ("prépublication arXiv" if d["type"] == "preprint" else f"évaluée ({d['type']}, {d['container']})")
        rows.append((key, ident, status, f"{first} et al., {d['year']}, « {d['title']} » — {peer}", role))
        time.sleep(0.3)
    (OUT / "references.bib").write_text("\n".join(bib), encoding="utf-8")
    (OUT / "references-raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# Vérification des références ({date.today().isoformat()})",
          "Chaque entrée est interrogée sur Crossref (DOI) ou l'API arXiv ; le fichier `references.bib` est généré "
          "à partir des métadonnées retournées, après contrôle automatique du premier auteur et d'un mot du titre. "
          "Une vérification automatique ne remplace pas la lecture : l'adéquation du contenu à la phrase citée est "
          "contrôlée séparément (`reviews/`).", "",
          "| clé | identifiant | statut | métadonnées retournées | rôle |", "| --- | --- | --- | --- | --- |"]
    md += [f"| {k} | {i} | {s} | {m} | {r} |" for k, i, s, m, r in rows]
    n_ok = sum(1 for r in rows if r[2] == "VÉRIFIÉE")
    md += ["", f"**{n_ok} / {len(rows)} entrées vérifiées.**"]
    (OUT / "references-verification.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{n_ok}/{len(rows)} vérifiées")
    for r in rows:
        if r[2] != "VÉRIFIÉE":
            print(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
