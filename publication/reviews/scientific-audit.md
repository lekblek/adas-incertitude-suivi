# Audit scientifique de l'article existant (avant réécriture)

Périmètre : manuscrit original `paper/article.md` (conservé), code `backend/`, protocoles `configs/protocol/`, journal, exports `paper/tables/`, preuves de phases. Date : 2026-12-02.

## A. Ce qui est solide
- Protocoles scellés par commit avant lecture du test (simulation `04886c9`, KITTI `d3bfd3a`), hashes des checkpoints, du split et des caches de détection ; test lu une seule fois par domaine.
- Trois comparateurs strictement appariés (mêmes détections, mêmes Q, P0, modèle de mouvement), covariance validée (Joseph, Cholesky), prédiction seule sans détection, dénominateurs et taux de manques rapportés.
- Résultats négatifs rapportés sans réglage a posteriori ; chiffres de l'article vérifiés automatiquement contre les exports (`verify_paper`).

## B. Faiblesses identifiées (par gravité)
| # | Constat | Gravité | Traitement dans la révision |
|---|---|---|---|
| 1 | **Q optimal au bord de la grille** (3000 en simulation, 30000 sur KITTI) : le filtre suit presque la mesure brute, ce qui réduit mécaniquement l'influence de R. L'article le signalait sans le quantifier. | Majeure | Analyse de sensibilité à Q **sur la validation** (exploratoire, `reproducibility/sensitivity_q.py`) ; limite et menace à la validité explicitées ; aucune modification du protocole scellé. |
| 2 | **Puissance statistique** : 5 unités par domaine ; l'IC bootstrap percentile à n = 5 est peu fiable et la valeur p exacte minimale est 0,0625 (bilatéral). | Majeure | Test de permutation exact par inversion de signes, ajouté comme complément **post hoc** (`diagnostics.py`) ; formulation des conclusions en « non soutenue avec incertitude », jamais « pas d'effet ». |
| 3 | **Définition « dégradé » sur KITTI** : seuil de score 0,974 (percentile 25 de validation) ⇒ toutes les trajectoires de test sont « dégradées » ; le sous-ensemble primaire n'isole pas des conditions difficiles. | Majeure | Signalé comme menace à la validité de construction ; résultat « toutes frames » rapporté en parallèle ; pas de redéfinition rétroactive. |
| 4 | **Biais détection−GT sur KITTI** (conventions de boîte) : résidus d'entraînement de moyenne ≈ (−3,8 ; +1,3) px, RMS 8,06 px dont ≈ 7,0 px après retrait de la moyenne. Un R plus grand n'enlève pas un biais ; l'erreur absolue est surtout structurelle. | Majeure | Diagnostic sur données d'**entraînement** uniquement ; discussion ; hypothèse d'une correction de biais proposée en perspective (non testée). |
| 5 | **Circularité du simulateur** : les indices observables sont dérivés de la qualité latente qui génère le bruit ; la baseline « confiance » est donc favorisée par construction. | Moyenne | Discuté ; le résultat négatif de H2 en est d'autant plus informatif ; pas de généralisation. |
| 6 | **Association verrouillée par oracle** : sépare l'estimation de l'association mais n'est pas opérationnelle ; H3 en ligne seulement diagnostique, HOTA non implémenté. | Moyenne | Étiquetée partout ; HOTA listé comme non réalisé ; IDF1 et commutations d'identité uniquement. |
| 7 | **Antériorité** : prédire R à partir d'indices existe (S5 et travaux sur l'estimation adaptative des bruits) ; la nouveauté est une évaluation contrôlée et pré-enregistrée, pas le principe. | Moyenne | Positionnement réécrit ; revue de littérature étendue et vérifiée (27 références). |
| 8 | **Reproductibilité** : checkpoints hors Git ; entraînement GPU non déterministe bit à bit ; relance de `train` invalide le scellement. | Moyenne | Checkpoints (≈ ko) publiés avec leurs SHA-256 dans les matériaux supplémentaires ; procédure de vérification documentée. |
| 9 | **Hétérogénéité des séquences de test** : 0016 pèse 2023 images éligibles contre 64 pour 0012 ; la séquence 0010 (2 trajectoires) concentre la variance entre graines. | Moyenne | Résultats par séquence en table ; moyenne non pondérée par séquence conservée (pré-enregistrée). |
| 10 | **Métriques** : écart de couverture |cov − 0,95| pénalise symétriquement sur- et sous-couverture ; vitesse GT = différence finie (proxy) ; erreur en px non normalisée par la taille de boîte. | Mineure | Courbes de couverture/direction de l'écart ; vitesse non rapportée ; limite notée. |
| 11 | **Comparaisons multiples** : deux familles d'hypothèses (H1, H2) et plusieurs sous-ensembles ; seule la décision primaire est confirmatoire. | Mineure | Étiquettes confirmatoire/exploratoire dans les tableaux. |
| 12 | **Rédaction** : manuscrit court, structure partielle (pas d'abstract anglais, pas de menaces à la validité, état de l'art de 5 références), figures bitmap sans barres d'erreur ni code de génération consolidé. | Majeure (forme) | Réécriture complète bilingue, figures vectorielles régénérées par script, sections manquantes ajoutées. |

## C. Affirmations à ne pas faire
Aucune généralisation à d'autres détecteurs, caméras, conduite réelle ou ADAS ; aucune affirmation de causalité sur les raisons de l'échec (hypothèses seulement) ; aucun score KITTI officiel (split maison sur les séquences d'entraînement).

## D. Plan d'amélioration (exécuté ensuite)
1. Bibliographie vérifiée par API (27 références, `bibliography/`).
2. Expériences complémentaires non confirmatoires : sensibilité à Q (validation), permutation exacte, biais de résidus (train).
3. Figures vectorielles + tables régénérées par script (`scripts/make_figures.py`).
4. Manuscrits FR et EN indépendants (Markdown source → DOCX via pandoc → PDF via Word), vérification visuelle page par page.
5. Relecture interne par rôles (méthodologie, statistiques, bibliographie, langue, mise en page, intégrité), corrections consignées.
6. Rapport final de validation.
