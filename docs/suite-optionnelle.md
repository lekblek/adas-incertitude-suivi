# Clôture du projet et pistes optionnelles (2 décembre 2026)

## État de clôture
- Phases 00–12 terminées ; H1 (KITTI) et H2 (simulation) **non soutenues** (protocoles scellés, runs 6c1c41e33bf46acb et e7ff2fb0c26c32e2).
- Extensions E1–E4 exécutées sous protocole figé (`docs/protocole-extensions.md`) : 60 graines, TOST d'équivalence, correction de biais KITTI, annexes.
- Manuscrits FR/EN (DOCX + PDF, 15 pages chacun, 29 références vérifiées Crossref/arXiv) dans `publication/` ; tableau comparatif (§9) et FPN/ResNet inclus.
- Docker : images construites, `deploy/demo_check.py` OK. Dépôt publié : https://github.com/lekblek/adas-incertitude-suivi (branche `main`).
- Régénération : `publication/README.md`. Validation : `publication/reviews/final-validation.md`.

## Optionnel — pour approfondir (par valeur scientifique décroissante)
1. **Nouveau protocole pré-enregistré plus puissant** : plus de séquences KITTI (le signe KITTI dépend d'une séquence, n = 5), plusieurs détecteurs. Seul moyen de départager H1 ; condition préalable à une soumission en revue.
2. **Q = 300 avec baselines re-réglées sur l'erreur de validation** (Q est au bord de la grille sur KITTI, optimum de validation en simulation à 300).
3. **Validation croisée par séquence** (leave-one-sequence-out complet, y compris réentraînement).
4. **Réconcilier la config « confiance »** (σ0=4, g=1 scellée vs re-réglage de sensibilité (6 ; 0)).
5. **Simulation H3 dans le texte** (résultats existants, non rédigés).
6. **HOTA** non implémenté (IDF1 seulement) ; **vue KITTI dans l'UI**.

## Optionnel — finitions
- Adam (ICLR 2015) : venue à confirmer auprès de l'éditeur (les autres références sans DOI sont vérifiées sur pages officielles).
- ORCID, affiliation (optionnel) ; financement et conflits au §15 des sources.
- Lint : 5 avertissements mineurs dans `publication/scripts`.
- Points de contrôle GPU non reproductibles bit à bit.

## Règles à conserver en cas de reprise
Pixels et px/s uniquement ; trois comparateurs avec même modèle, Q, P0, détecteur et cache ; covariance stable (Joseph, Cholesky) ; association « locked » = diagnostic ; sceller le protocole avant de lire le test ; ne jamais relancer le test comme référence ; aucune mesure ni référence inventée ; pas de données KITTI ni poids volumineux dans Git.

## Limites de maturité
Brouillon technique honnête sur résultats négatifs, **non prêt à la soumission** en revue ; adapté à un atelier « negative results » ou à un rapport technique/arXiv. La revue interne simulée n'est pas une évaluation par les pairs.
