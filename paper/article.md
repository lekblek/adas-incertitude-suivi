# Covariance de mesure apprise dans un filtre de Kalman 2D de piétons : évaluation contrôlée en simulation (résultat négatif) et protocole réel en attente

**Statut du manuscrit** : version fondée **uniquement sur la simulation**. L'évaluation sur données réelles (KITTI) n'a **pas** été exécutée : les données ne sont pas présentes sur la machine de travail. L'hypothèse H1 (données réelles) est donc **non évaluée**. Aucun énoncé ci-dessous ne concerne des piétons réels, des mètres ou des vitesses physiques.

## Résumé
**Contexte.** Un suivi de piétons dans l'image repose sur un filtre de Kalman dont la covariance de mesure R est souvent fixe. **Question.** Prédire R par un petit réseau (MLP) à partir d'indices causaux de la détection (score, taille, position, netteté, luminosité) améliore-t-il l'erreur de position et la calibration par rapport à R fixe ou à R fonction du score ? **Méthode.** Trois filtres partagent modèle de mouvement, Q, P0, détections ; seul R diffère. Évaluation sur des scènes simulées dont la vérité terrain est artificielle, protocole scellé avant lecture du test (graines 11, 23, 37, 53, 71 ; dix scénarios). **Résultat.** Sur le scénario primaire hétéroscédastique, l'erreur moyenne est de 3,25 px (R fixe), 3,09 px (R confiance) et 3,08 px (R appris) ; le gain de l'appris sur la meilleure baseline est de 0,18 % contre un seuil préenregistré de 5 %, et l'écart de couverture 95 % ne s'améliore pas (−0,94 point de pourcentage ; seuil +2). **H2 n'est pas soutenue.** **Limites.** Cinq scènes par scénario, un seul générateur, un coefficient Q élevé qui peut masquer l'effet de R, aucune donnée réelle. Aucune revendication ADAS.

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
Simulation uniquement, un seul générateur ; association verrouillée par oracle ; Q de bord de grille levée à 3000 après deux amendements ; pas de HOTA ; pas de données réelles ni de caméra mobile ; les « degrés de dégradation » sont ceux du simulateur. Un échec en simulation ne dit rien sur KITTI, et inversement. Aucune validation automobile.

## 7. Travaux en attente : H1 sur KITTI
Le code de lecture, le split scellé (`configs/protocol/splits_v1.json`, 12/4/5 séquences par identifiants, sha256 e706a3c9…ab036a) et l'appariement sont prêts et testés sur jeu synthétique ; l'audit, la détection, l'entraînement et l'évaluation réels restent à faire (procédure : `docs/preuve-phases/phase-06.md`). Aucun résultat réel n'est rapporté.

## 8. Conclusion
Dans ce banc d'essai simulé, un R prédit par MLP n'améliore pas de façon préenregistrée l'erreur ni la calibration par rapport à une règle fondée sur la confiance ; l'hypothèse n'est pas soutenue. L'effet sur données réelles est inconnu.

## 9. Disponibilité
Code et configurations dans ce dépôt ; commit de scellement `04886c9158a376fdb80a9d24634ab98fdde19e69` ; protocole `configs/protocol/experiments_v1.yaml` ; exports `paper/tables/*` (SHA-256 du CSV brut : d1225d9518e5b8a7595acbea159dca1cf6bccb6e06498820dcd6a75c33990ddf). Poids de détection : torchvision Faster R-CNN R50-FPN COCO_V1, SHA-256 258fb6c6…ac384 (non utilisés dans ces résultats simulés).

## Références
S1 Bewley et al., SORT, 2016 (arXiv 1602.00763). S2 Wojke et al., Deep SORT, 2017 (arXiv 1703.07402). S3 Revach et al., KalmanNet, 2022 (arXiv 2107.10043). S4 Klein et al., incertitude dans le filtrage guidé par les données, 2022 (arXiv 2110.04738). S5 Ulreich, Kaup, Ebert, SDF 2024. Détails : `docs/17-bibliographie.md`.
