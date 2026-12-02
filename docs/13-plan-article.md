# Plan d'article scientifique fondé sur les sorties

**Titre provisoire** : « Estimation 2D de piétons sous dégradation des détections : évaluation contrôlée d'une covariance de mesure apprise dans un filtre de Kalman ».

**Résumé à compléter après phase 11** : contexte [___], question [___], méthode et baselines [___], données et effectifs [___], métriques et incertitudes [___], résultat effectif [___], limites [___]. Aucune valeur fictive, aucun qualificatif « robuste » sans condition mesurée.

1. **Introduction** : enjeux perceptifs et distinction image / monde, question, H1 et contributions réellement démontrées.
2. **État de l'art** : SORT, Deep SORT, KalmanNet et ses incertitudes, incertitude adaptative 3D publiée ; préciser que prédire `R` a des antécédents [S1–S5].
3. **Méthode** : repères, `F/Q/H/R`, observations, entrées causales, paramétrisation SPD, entraînement des résidus, association oracle vs en ligne, coût et implémentation.
4. **Protocole** : simulation, KITTI, split, détecteur fixe, hypothèse/seuils gelés, comparateurs, métriques, graines, bootstrap, licence et matériel.
5. **Résultats** : tableau nombre de scènes/identités/frames par split ; erreur par méthode et régime avec IC ; couverture et NLL ; HOTA et identité en suivi en ligne ; ablations et latence ; **remplir exclusivement via exports** `results/runs/*`.
6. **Discussion** : confirmation ou échec selon règles 03 ; biais de sélection des frames, incohérences calibration/erreur, cas d'occlusion, alternatives.
7. **Limites** : calibration vis-à-vis d'une GT imparfaite, petite taille, caméra mobile, changements de domaine, licences et absence de validation automobile.
8. **Conclusion** : réponse conditionnée aux données observées ; travaux futurs cyclistes, 3D/radar si les nouvelles données le permettent.
9. **Disponibilité** : commit, manifestes, code/figures et données accessibles dans les limites contractuelles ; bibliographie selon 17.

## Figures et tableaux générés automatiquement

| Référence | Donnée requise | Validation avant insertion |
| --- | --- | --- |
| Fig. 1 | schéma de flux dérivé de 06 | légende précise types d'entrée et GT |
| Fig. 2 | série temporelle simulée `x`, `z`, `P` | graine, axes et unités visibles |
| Fig. 3 | courbes de couverture 50/80/95 % | calcul par séquence et nombres valides |
| Fig. 4 | paires d'erreurs par séquence | montrer toutes les séquences test, sans cherry-picking |
| Tab. 1 | comparateurs/mêmes détections | hashes et variantes d'association |
| Tab. 2 | résultats principaux et IC | export signé, métrique primaire, manques |
| Tab. 3 | sous-groupes, HOTA/IDF1 et ablations | étiquettes confirmatoire/exploratoire |

`paper/figures/` et `paper/tables/` sont des sorties générées ; un script reconstruit chacune depuis le manifeste. Un tableau peut rester vide si le résultat manque, avec raison documentée. Révision : vérifier références contre 17, calculs contre 10, chaque phrase chiffrée contre export, cohérence des arrondis et absence de revendication ADAS. Un échec de H1 n'empêche pas la rédaction.
