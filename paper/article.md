# Covariance de mesure apprise dans un filtre de Kalman 2D de piétons : résultats négatifs en simulation et sur KITTI

**Statut du manuscrit** : simulation (hypothèse H2) et données réelles KITTI Tracking (hypothèse H1) évaluées une fois chacune sur un protocole scellé ; **les deux résultats sont négatifs**. Les erreurs sont des distances en pixels entre centres de boîtes 2D ; aucune conversion en mètres ou en vitesses physiques.

## Résumé
**Contexte.** Un suivi de piétons dans l'image repose sur un filtre de Kalman dont la covariance de mesure R est souvent fixe. **Question.** Prédire R par un petit réseau (MLP) à partir d'indices causaux de la détection (score, taille, position, netteté, luminosité) améliore-t-il l'erreur de position et la calibration par rapport à R fixe ou à R fonction du score ? **Méthode.** Trois filtres partagent modèle de mouvement, Q, P0, détections ; seul R diffère. Évaluation sur des scènes simulées dont la vérité terrain est artificielle, protocole scellé avant lecture du test (graines 11, 23, 37, 53, 71 ; dix scénarios). **Résultat.** Sur le scénario primaire hétéroscédastique, l'erreur moyenne est de 3,25 px (R fixe), 3,09 px (R confiance) et 3,08 px (R appris) ; le gain de l'appris sur la meilleure baseline est de 0,18 % contre un seuil préenregistré de 5 %, et l'écart de couverture 95 % ne s'améliore pas (−0,94 point de pourcentage ; seuil +2). **H2 n'est pas soutenue.** **Limites.** Cinq scènes par scénario, un seul générateur, un coefficient Q élevé qui peut masquer l'effet de R, aucune donnée réelle. **Données réelles (KITTI, 5 séquences de test, 32 trajectoires, association verrouillée par oracle).** Sur le sous-ensemble dégradé, l'erreur par séquence est de 7,03 px (R fixe), 7,02 px (confiance) et 8,34 px (appris) ; l'appris est moins bon (−18,8 %), les IC de la baisse d'erreur incluent 0 et l'écart de couverture ne s'améliore pas (−0,4 pp). **H1 n'est pas soutenue.** Aucune revendication ADAS.

## 1. Introduction
Les filtres de suivi type SORT [S1] et Deep SORT [S2] traitent la covariance de mesure comme un réglage global. Des travaux ont rendu des composantes du filtre apprenables [S3], étudié l'incertitude associée [S4] et fait varier le bruit de mesure en 3D [S5] ; prédire R a donc des antécédents, et la présente étude n'est pas présentée comme nouvelle dans son principe. La question testée est étroite : dans un cadre 2D contrôlé où la qualité de détection varie, R appris bat-il deux baselines raisonnables selon des seuils fixés avant le test ? Tout est en pixels (centres de boîtes) et en px/s ; rien n'est converti en mètres.

## 2. Méthode
État [u, v, du, dv], vitesse constante, observation [u, v], accélération blanche de densité q (px²/s⁴). Gain par résolution de Cholesky, mise à jour de Joseph, vérifications explicites (dt, NaN, R et P définies positives). Une détection absente donne une prédiction seule. Trois fournisseurs de R : **fixe** (σ unique), **confiance** (σ(1+g(1−score))), **appris** (MLP 2×32 tanh, deux variances diagonales bornées, entraîné par vraisemblance gaussienne sur les résidus de détection d'apprentissage, cinq initialisations, GPU). Réglages (Q, P0, σ, g) choisis sur la validation uniquement : Q = 3000 px²/s⁴ (optimum intérieur de la grille finale après deux amendements pré-test consignés au journal).

## 3. Protocole
Simulateur à qualité latente variable (bruit caché, indices observables). Dix scénarios (hétéroscédastique, occlusions courtes et longues, pertes de détection 10 % et 30 %, bruit faible et fort, sauts, faux positifs croisés). Entraînement : graines 1001–1012 ; validation : 2001–2004 ; test : 11, 23, 37, 53, 71. Protocole, hashes de points de contrôle et réglages scellés au commit `04886c9` avant toute évaluation de test. Mode d'association : **verrouillée** (oracle, diagnostique, jamais présentée comme opérationnelle). Trajectoires éligibles : hauteur ≥ 25 px et ≥ 5 images consécutives. Règle de décision : gain d'erreur ≥ 5 % face à la meilleure baseline, amélioration de l'écart de couverture ≥ 2 points, IC bootstrap apparié (B = 10 000, graine 20261202, unité = scène) excluant 0 face aux deux baselines, taux de prédictions manquantes ≤ +2 points ; moins de 5 unités → « insuffisante ».

## 4. Résultats (run `6c1c41e33bf46acb`, exécuté une seule fois)
**Tableau 1 — scénario primaire hétéroscédastique, toutes frames éligibles (2250 par méthode, 5 scènes)** (`paper/tables/test_means_all.csv`)

| Méthode | Erreur L2 moyenne (px) | Couverture 95 % | Écart de couverture (pp) | Manques |
| --- | --- | --- | --- | --- |
| R fixe | 3,246 | 0,924 | 2,64 | 0 |
| R confiance | 3,088 | 0,985 | 3,53 | 0 |
| R appris | 3,083 | 0,986 | 3,59 | 0 |

Écart de couverture = |couverture observée − 95 %|. Les deux baselines et l'appris sont proches ; la baisse d'erreur de l'appris face à « confiance » est de 0,0055 px (IC 95 % [−0,013 ; +0,019] ; il inclut 0). Face à R fixe la baisse est de 0,163 px (IC [0,143 ; 0,182]) mais la meilleure baseline est « confiance ». Dispersion entre les cinq réseaux appris : écart-type 0,013 px.

**Décisions préenregistrées** (`sim_test_analysis_6c1c41e33bf46acb.json`) : H2 primaire (hétéroscédastique, toutes frames) **non soutenue** (gain 0,18 % < 5 % ; amélioration de couverture −0,94 pp < 2 pp) ; sous-groupe dégradé du même scénario (exploratoire) : gain 2,0 %, non soutenue ; scénarios autres que hétéroscédastique (40 unités) : gain −0,04 %, non soutenue ; ensemble poolé (45 unités) : gain −0,01 %, non soutenue.

**Sous-groupe dégradé (exploratoire, 134 frames éligibles sur 5 scènes hétéroscédastiques)** : erreur 4,14 / 3,81 / 3,73 px (fixe / confiance / appris) — voir `paper/tables/test_means_degraded.csv`. L'écart de couverture de R fixe y est de 14,9 pp contre 4,2 (confiance) et 4,5 (appris) : l'utilité d'une covariance dépendant des indices est visible, mais la règle « confiance » en capte déjà l'essentiel.

**Ablations (hétéroscédastique, exploratoire)** : appris 3,083 px ; sans image 3,103 ; sans score 3,086 ; constant 3,171 px avec le plus petit écart de couverture (1,27 pp). Les différences d'erreur sont de l'ordre de la dispersion entre scènes (≈ 0,11–0,12 px) ; aucune conclusion causale.

**Suivi en ligne (diagnostic H3)** : sur 45 scènes, ΔIDF1 = +0,085 face à R fixe et +0,016 face à « confiance » ; commutations d'identité moyennes −4,35 et −0,75. HOTA n'est pas implémenté (écart consigné) ; le verdict H3 « ok » signifie seulement non-dégradation sur ces deux mesures en simulation.

Figures : `paper/figures/erreur_par_scenario.png`, `ecart_couverture.png`, `fiabilite.png`.

## 5. Discussion
H2 échoue : le réseau n'apporte pas de gain mesurable au-delà d'une règle simple fondée sur le score, alors que le simulateur génère un bruit caché relié à des indices observables. Explications possibles, **non testées** : (i) le modèle de mouvement commun est mal ajusté aux scénarios à sauts, d'où un Q très élevé (3000) ; le filtre suit alors presque la mesure brute, ce qui réduit l'effet de R ; (ii) cinq scènes par scénario donnent peu de puissance ; (iii) le lien entre score et bruit simulé est fort, donc la baseline « confiance » est proche de l'optimum. Aucun réglage n'a été modifié après le test ; toute variation (Q par régime, autre modèle de mouvement) constituerait une nouvelle hypothèse non rétroactive.

## 6. Limites
Simulation et un seul jeu réel de petite taille, un seul générateur ; association verrouillée par oracle ; Q de bord de grille levée à 3000 après deux amendements ; pas de HOTA ; caméra mobile non traitée comme telle ; les « degrés de dégradation » sont ceux du simulateur. Un échec en simulation ne dit pas ce qu'il en est sur KITTI : les deux résultats ont été obtenus séparément. Aucune validation automobile.

## 7. Données réelles : KITTI Tracking (H1)
**Données et split.** KITTI Tracking, caméra gauche, piétons, 10 Hz supposé. Le split initial (`splits_v1`, calculé sur les identifiants seuls) s'est révélé inexploitable à l'audit (4 séquences de test utilisables, 23 trajectoires d'entraînement) : il a été **amendé avant toute métrique de méthode**, à partir de comptages seulement (`splits_v2`, sha256 38798f21…09f61, journal). Les 6 séquences sans piéton éligible sont écartées. Test : 0010, 0012, 0014, 0016, 0017 ; validation : 0001, 0002, 0015 ; entraînement : 0000, 0004, 0007, 0009, 0011, 0013, 0019. Détecteur figé (Faster R-CNN COCO, seuil 0,3), mêmes détections pour toutes les méthodes. Appariement détection–GT : IoU ≥ 0,5, Hongrie. Dégradé : occlusion KITTI ≥ 2 ou score < 0,974 (25e percentile des scores appariés de validation). Réglage (Q = 30000 px²/s⁴, bord de la grille ; σ fixe 6 px ; confiance σ0 = 4 px, gain 1) et MLP (5 graines, 5 513 boîtes) sur validation/entraînement ; protocole scellé au commit `d3bfd3a` avant lecture du test ; run `e7ff2fb0c26c32e2` exécuté une fois.

**Tableau 2 — sous-ensemble dégradé, moyenne non pondérée sur 5 séquences de test (32 trajectoires)** (`paper/tables/kitti_test_per_sequence_e7ff2fb0c26c32e2.csv`)

| Méthode | Erreur L2 moyenne (px) | Couverture 95 % | Écart de couverture (pp) | Manques |
| --- | --- | --- | --- | --- |
| R fixe | 7,03 | 0,847 | 13,54 | 3,55 % |
| R confiance | 7,02 | 0,791 | 17,90 | 3,55 % |
| R appris | 8,34 | 0,837 | 13,96 | 3,55 % |

Baisse d'erreur de l'appris (négative = l'appris est moins bon) : −1,31 px face à R fixe (IC 95 % [−4,17 ; +0,33]) et −1,32 px face à « confiance » (IC [−4,89 ; +1,03]). Gain face à la meilleure baseline : −18,8 % ; amélioration de l'écart de couverture : −0,4 pp. **H1 non soutenue** (effectif suffisant selon le critère préenregistré : 5 séquences, 32 trajectoires dégradées ≥ 30). Toutes les images (exploratoire) : 9,54 / 8,89 / 11,31 px (fixe / confiance / appris). Suivi en ligne (diagnostic, H3) : ΔIDF1 +0,001 face à R fixe et +0,008 face à « confiance » ; ID switches −1,8 et −6,4 en moyenne par séquence.

**Réserves.** Le seuil de dégradation (0,974) est si haut que toutes les trajectoires de test comptent comme dégradées : la condition « ≥ 30 trajectoires dégradées » est remplie de justesse (32) et n'isole pas des conditions réellement difficiles. Les séquences sont très hétérogènes (0016 : 2 023 images éligibles ; 0012 : 64) et les IC portent sur 5 unités. Une séquence (0010, 2 trajectoires) fait varier l'erreur de l'appris de 3,7 px (écart-type entre graines d'initialisation). Q est au bord de la grille. La GT KITTI n'est pas une position « vraie » du centre (écarts de convention de boîte), ce qui élève toutes les erreurs. Association verrouillée par oracle GT : diagnostic uniquement.

## 8. Conclusion
Dans ce banc d'essai simulé comme sur KITTI avec protocole scellé, un R prédit par MLP n'améliore pas, selon les seuils préenregistrés, l'erreur ni la calibration par rapport à R fixe ou à une règle fondée sur la confiance ; H2 et H1 ne sont pas soutenues. Sur KITTI l'appris est même moins bon en erreur moyenne, avec des incertitudes larges. Ces résultats ne disent rien d'autres détecteurs, d'autres modèles de mouvement ni d'un usage embarqué.

## 9. Disponibilité
Code et configurations dans ce dépôt ; commit de scellement `04886c9158a376fdb80a9d24634ab98fdde19e69` ; protocole `configs/protocol/experiments_v1.yaml` ; exports `paper/tables/*` (SHA-256 du CSV brut : d1225d9518e5b8a7595acbea159dca1cf6bccb6e06498820dcd6a75c33990ddf). Données KITTI non redistribuées (licence CC BY-NC-SA 3.0, à télécharger séparément). Exports réels : `paper/tables/kitti_test_*_e7ff2fb0c26c32e2.*` (SHA-256 du CSV brut : 09062235c00a33477a54f93725b73c04a90c06977956c0c9d7864a5d96bbe303) ; protocole `configs/protocol/experiments_kitti_v1.yaml`, split `configs/protocol/splits_v2.json`. Poids de détection : torchvision Faster R-CNN R50-FPN COCO_V1, SHA-256 258fb6c6…ac384 (utilisés pour KITTI uniquement).

## Références
S1 Bewley et al., SORT, 2016 (arXiv 1602.00763). S2 Wojke et al., Deep SORT, 2017 (arXiv 1703.07402). S3 Revach et al., KalmanNet, 2022 (arXiv 2107.10043). S4 Klein et al., incertitude dans le filtrage guidé par les données, 2022 (arXiv 2110.04738). S5 Ulreich, Kaup, Ebert, SDF 2024. Détails : `docs/17-bibliographie.md`.
