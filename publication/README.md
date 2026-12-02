# Publication — manuscrit scientifique (FR / EN)

Version de travail, **non soumise** ; projet clos (suite optionnelle : `../docs/suite-optionnelle.md`). Auteurs, affiliations, financement et conflits d'intérêts sont à renseigner par les auteurs.
L'article d'origine `paper/article.md` est conservé tel quel.

## Livrables

| Fichier | Rôle |
|---|---|
| `manuscript/fr/article-scientifique.docx` / `.pdf` | Version française (typographie française, virgule décimale) |
| `manuscript/en/scientific-paper.docx` / `.pdf` | Version anglaise (rédaction propre, pas une traduction littérale) |
| `manuscript/src/article-fr.md`, `paper-en.md` | Sources éditables (placeholders `{{clé}}` + citations `[@clé]`) |
| `manuscript/templates/` | `reference.docx` (styles Word), `ieee.csl` (style IEEE, dépôt officiel CSL) |
| `figures/svg`, `figures/png` | 5 figures × 2 langues, vectoriel + 300 dpi |
| `tables/` | Tableaux Markdown FR/EN, valeurs `{{clé}}` (JSON), sensibilité à Q, diagnostics |
| `bibliography/` | `references.bib`, `references-verification.md` (29/29 vérifiées Crossref/arXiv) |
| `supplementary-materials/checkpoints/` | 10 points de contrôle (≈10 Ko) + `SHA256SUMS.txt` |
| `reproducibility/` | Scripts des analyses complémentaires (sensibilité à Q, diagnostics, KITTI, synthèse E1–E3) |
| `reviews/` | Audit, revue interne, corrections, validation finale |

## Régénérer les documents (depuis la racine du dépôt)

```powershell
.venv\Scripts\python.exe publication\scripts\make_figures.py        # figures SVG + PNG
.venv\Scripts\python.exe publication\scripts\export_tables.py       # tableaux, valeurs, points de contrôle
.venv\Scripts\python.exe publication\scripts\make_reference_docx.py # modèle de styles Word (sans Word)
.venv\Scripts\python.exe publication\scripts\build_manuscripts.py   # DOCX via pandoc + citeproc
powershell -File publication\scripts\docx_to_pdf.ps1 publication\manuscript\fr\article-scientifique.docx publication\manuscript\en\scientific-paper.docx
```

Outils : pandoc ≥ 3.10 (équations OMML natives, citeproc), Microsoft Word (export PDF, polices incorporées), `pdftoppm`/`pdftotext` (contrôle visuel).
Tous les nombres du texte et des tableaux proviennent des exports `paper/tables/*` et `publication/tables/*` via `scripts/pubdata.py` et `build_values.py` : aucune valeur n'est saisie à la main dans les sources.

## Skills et outils de rédaction

Aucun skill externe n'a été installé sans provenance vérifiable. Trois skills locaux documentés ont été créés dans `~/.claude/skills/` (usage personnel, hors dépôt) :

| Skill | Usage |
|---|---|
| `sci-bibliography-verify` | Vérifier chaque référence contre Crossref/arXiv, générer le `.bib` depuis les métadonnées retournées |
| `sci-paper-bilingual` | Rédaction FR/EN avec intégrité des résultats et traçabilité chiffre → export |
| `sci-docx-pdf-build` | Pipeline pandoc → DOCX → PDF (Word) → PNG pour inspection |

Des suggestions de plugins de la bibliothèque de l'application (intégrité de la recherche, bureau de recherche) ont été proposées ; leur installation n'est pas confirmée et le travail ne dépend pas d'eux.

## Extensions E1–E4
Protocole : `docs/protocole-extensions.md`. E1 : `python -m adas_uncertainty.cli evaluate --config configs/protocol/experiments_sim_ext_v1.yaml --split test --confirm-sealed --out-root results/runs_ext` ; E3 : `python -m adas_uncertainty.pipeline_ext {train|seal|eval-validation|eval-test}` ; synthèse : `reproducibility/ext_summary.py`. Exports : `tables/e1_*`, `tables/e3_*`.

## Statut

Les résultats sont négatifs (H1 et H2 non soutenues). La revue interne simulée (agents) **n'est pas** une évaluation par les pairs externe. Voir `reviews/final-validation.md` pour les limites restantes.
