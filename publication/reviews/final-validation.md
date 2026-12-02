# Validation finale (2 décembre 2026)

## Livrables vérifiés
| Fichier | Pages | Contrôles |
|---|---|---|
| `manuscript/fr/article-scientifique.docx` / `.pdf` | 15 | A4, 33 équations OMML natives, 60 hyperliens/DOI actifs (60 annotations dans le PDF), polices incorporées (toutes), texte sélectionnable, pages inspectées en image |
| `manuscript/en/scientific-paper.docx` / `.pdf` | 15 | idem |

Le PDF est exporté depuis le DOCX final par Microsoft Word. Le DOCX contient le même texte (même source Markdown rendue deux fois) ; les résumés FR/EN sont identiques dans les deux documents. Aucun marqueur `{{...}}` résiduel. Tous les nombres proviennent des exports (`scripts/pubdata.py`, `build_values.py`).

## Améliorations
Réécriture complète (29 sections + annexe ; tableau comparatif des travaux voisins au §9, FPN/ResNet cités), figures régénérées (SVG + PNG, 5 × 2 langues) avec IC bootstrap et appariements, tableaux issus des exports, 29 références vérifiées Crossref/arXiv (aucune inventée), pipeline de génération scriptée, revue interne simulée et corrections (`peer-review.md`, `corrections.md`).

## Expériences complémentaires (exploratoires, étiquetées comme telles)
Sensibilité à Q (validation seule), tests de permutation exacts, biais des résidus d'entraînement, leave-one-sequence-out, ablations KITTI ; puis, protocole figé avant exécution (`docs/protocole-extensions.md`) : E1 (60 graines de simulation), E2 (TOST d'équivalence), E3 (correction du biais KITTI estimée sur le train, seconde passe exploratoire du test), E4 (annexes hyperparamètres et pseudo-code). Aucun réglage sur le test.

## Compétences (skills)
Trois skills locaux documentés créés (`sci-bibliography-verify`, `sci-paper-bilingual`, `sci-docx-pdf-build`, dans `~/.claude/skills/`). Aucun skill tiers installé sans provenance vérifiable. Installation de plugins de la bibliothèque : non confirmée.

## Limites restantes / interventions humaines nécessaires
- Affiliation, ORCID, financement, conflits d'intérêts : à fournir (auteur : Blek Gedeon ; l'outil d'IA est déclaré comme assistance, non comme auteur).
- Revue interne simulée ≠ évaluation par les pairs. Aucune revue externe.
- Faits depuis : plus de graines (60), TOST, correction du biais, annexes hyperparamètres et pseudo-code. Restent non faits : validation croisée par séquence, Q = 300 (optimum d'erreur de validation) avec baselines re-réglées sur l'erreur, plus de séquences KITTI, réconciliation de la config « confiance » (σ0=4, g=1 vs re-calibration), simulation H3 dans le texte, espaces insécables à vérifier dans le DOCX, Adam (ICLR 2015) à confirmer auprès de l'éditeur (les quatre autres références sans DOI sont vérifiées sur les pages officielles).
- Docker : images construites et `demo_check.py` OK contre l'API conteneurisée (2 déc. 2026) ; HOTA non implémenté ; points de contrôle GPU non reproductibles bit à bit.
- Lint : 5 avertissements mineurs restants dans `publication/scripts` (hors backend) ; backend : 58 tests passent.

## Maturité
Brouillon technique solide et honnête sur des résultats négatifs ; **non prêt à la soumission** tel quel (effectif de 5 unités, un détecteur, Q au bord de la grille, signe KITTI dépendant d'une séquence). Mieux adapté à : atelier ou « negative results track » (ex. ateliers de vision/robotique, ML Reproducibility/ICBINB, Data-centric), ou à un rapport technique/arXiv, avant un nouveau protocole pré-enregistré plus puissant pour une revue (ex. fusion de capteurs/ITS). Venues citées à titre d'orientation, non vérifiées (dates, formats).

## Notation indicative (/5, auto-évaluation, non une mesure externe)
Rigueur 3,5 · Originalité 2 · Méthodologie 3 · Reproductibilité 4 · Bibliographie 3,5 · Pertinence 3 · Qualité FR 3,5 · Qualité EN 3,5 · Figures 3,5 · Mise en page 3,5 · Maturité de soumission 2,5.
