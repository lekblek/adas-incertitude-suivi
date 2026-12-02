# État de l'art ciblé et positionnement

Sources primaires vérifiées dans 17. La description d'une publication n'implique ni reproduction fidèle ni comparaison expérimentale déjà effectuée.

| Travail publié | Mécanisme essentiel | Rapport à notre essai | Différence à vérifier |
| --- | --- | --- | --- |
| SORT, Bewley et al., ICIP 2016 [S1] | Détection + Kalman + association hongroise ; détecteur déterminant | Référence d'ingénierie pour le suivi multiobjet | Notre filtre n'est pas une réinvention de SORT ; mesurer l'effet de `R` à détections communes |
| Deep SORT, Wojke et al., 2017 [S2] | Ajoute une mesure d'apparence pour limiter les échanges d'identité | Contrôle conceptuel des occlusions et de l'association | Une meilleure réidentification ne démontre pas une covariance mieux calibrée |
| KalmanNet, Revach et al., 2021/2022 [S3] | Réseau récurrent intégré au filtrage, apprentissage du mécanisme d'estimation avec dynamique partiellement connue | Précédent majeur des filtres assistés par apprentissage | Ici seules les variances diagonales de `R_t` proviennent d'indices de détection ; ne pas appeler notre réseau KalmanNet |
| Klein et al., ICASSP 2022 [S4] | Étudie la quantification de l'incertitude de KalmanNet | Montre la nécessité d'évaluer l'incertitude, pas seulement l'erreur | Nos métriques portent explicitement sur la covariance prédite et a posteriori |
| Ulreich, Kaup & Ebert, SDF 2024 [S5] | Incertitude d'un détecteur 3D utilisée comme variance de mesure pour suivi, sur nuScenes | **Précédent direct** du principe de covariance adaptative | Notre étude est une réplication/variation contrôlée en 2D piéton, métadonnées et comparateur heuristique ; nouveauté non revendiquée |
| HOTA, Luiten et al., IJCV 2020 [S6] | Sépare erreurs de détection, association et localisation | Évaluation du suivi complet | Ne remplace pas RMSE et calibration de position |

## Proposition exacte

Un petit réseau prédit la variance conditionnelle des erreurs du centre d'une boîte 2D en x et y, à partir de confiance, taille relative, indicateurs de netteté/luminosité de l'image ou de la région et d'un indicateur d'observation manquante (jamais utilisé pour inventer une mesure). Deux sorties positives bornées forment `R_t`. Le Kalman garde `F`, `H` et `Q` communs aux baselines. Mesurer si ce choix améliore **simultanément** erreur de position et couverture probabiliste sur des séquences nouvelles, surtout sous dégradation. L'entraînement et l'évaluation sont séparés par séquence ; aucune métadonnée annotée à la main uniquement disponible au test ne sert d'entrée au réseau.

## Contribution possible, conditionnelle

La contribution défendable est un **protocole reproductible et une analyse comparative** de covariance apprise sur données 2D piéton avec séparation entre estimation et association, incluant les résultats négatifs. Il faudrait une recherche bibliographique additionnelle et des résultats réels pour qualifier une innovation méthodologique ; ni le réseau prédisant `R_t`, ni Kalman + réseau, ni l'application Angular ne sont annoncés comme nouveaux.

Choix purement techniques : FastAPI, Angular, structure des modules, Docker, format JSON et styles des graphiques. La qualité de l'interface ne valide aucune hypothèse.
