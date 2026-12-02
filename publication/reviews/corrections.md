# Corrections et écarts constatés

| # | Constat | Origine | Action |
|---|---|---|---|
| 1 | L'article d'origine disait « dix scénarios » ; il y en a 9 + 1 de fumée | audit | corrigé dans le nouveau manuscrit (annexe A : 9 scénarios) ; `paper/article.md` conservé inchangé |
| 2 | Affirmation initiale « Q au bord de la grille en simulation » fausse (optimum 3 000 intérieur ; bord = KITTI 30 000) | rédaction | corrigé FR et EN |
| 3 | DOI Klein 2022 deviné, faux | `verify_references.py` | corrigé via requête Crossref (10.1109/icassp43922.2022.9746732) |
| 4 | Légende tableau 3 : 3,7 px = toutes images, non dégradé (2,7 px) | revue statistique | corrigée |
| 5 | Résumés FR/EN non équivalents, décimales mélangées | revue langue | résumés repris de l'autre source, valeurs par langue |
| 6 | Dépendance du résultat KITTI à la séquence 0010 non rapportée | revue statistique | analyse leave-one-out ajoutée (`reproducibility/kitti_extra.py`) |
| 7 | Ablations KITTI non rapportées | revue statistique | ajoutées |
| 8 | Étiquettes « prépublication » périmées | revue bibliographique | .bib corrigé (venues à confirmer) |
| 9 | Backprop KF = précédent direct, minimisé | revue bibliographique | §2/§9 corrigés |
| 10 | Surinterprétations causales | revue intégrité | reformulées en hypothèses non testées |
| 11 | Script de gabarit Word via COM bloquait (instances Word orphelines) | outillage | remplacé par `make_reference_docx.py` (sans Word) ; Word ne sert plus qu'à l'export PDF |

Aucune valeur numérique n'a été modifiée dans les exports : seuls le texte, la légende et la présentation ont changé.
