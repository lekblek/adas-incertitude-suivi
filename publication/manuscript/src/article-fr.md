---
title: "Covariance de mesure apprise dans un filtre de Kalman pour le suivi 2D de piétons : une évaluation contrôlée, pré-enregistrée, aux résultats négatifs en simulation et sur KITTI"
author: "Blek Gedeon, chercheur indépendant"
date: "2 décembre 2026 — version de travail, non soumise"
lang: fr-FR
---

**Mots-clés** : filtre de Kalman ; covariance de mesure ; incertitude aléatoire ; suivi de piétons ; calibration ; évaluation pré-enregistrée ; résultat négatif.

# Résumé

**Contexte.** Dans un suivi de piétons fondé sur un filtre de Kalman, la covariance de mesure R est le plus souvent un réglage global. Faire dépendre R de la qualité de chaque détection est une idée ancienne ; sa valeur pratique dans un suivi image 2D n'a toutefois pas, à notre connaissance, été établie par une évaluation contrôlée et pré-enregistrée. **Question.** Un petit réseau (MLP à deux couches de 32 unités) qui prédit deux variances de mesure à partir d'indices causaux de la détection (score, taille et position relatives de la boîte, netteté, luminosité) améliore-t-il l'erreur de position et la calibration par rapport à un R fixe ou à un R fonction du score ? **Méthode.** Trois filtres de Kalman à vitesse constante partagent détections, modèle de mouvement, Q et P₀ ; seul R diffère. L'évaluation, en association verrouillée par oracle, porte sur des scènes simulées (hypothèse H2) et sur cinq séquences de test de KITTI Tracking (hypothèse H1). Protocoles, seuils et réglages ont été figés avant la lecture du test ; les métriques primaires de test n'ont été lues qu'une fois par domaine, les analyses supplémentaires sur le test étant signalées comme exploratoires. **Résultats.** En simulation hétéroscédastique, l'erreur moyenne est de {{s_err_fixed}} px (R fixe), {{s_err_confidence}} px (R confiance) et {{s_err_learned}} px (R appris) ; le gain de l'appris sur la meilleure baseline est de {{h2_gain}} % pour un seuil de 5 %. Sur KITTI (sous-ensemble dégradé, {{h1_n_deg_traj}} trajectoires), l'erreur est de {{k_err_fixed}}, {{k_err_confidence}} et {{k_err_learned}} px : l'appris est moins bon ({{h1_gain}} %). H2 et H1 ne sont pas soutenues. Des extensions exécutées ensuite le confirment : avec 60 graines de simulation supplémentaires, l'appris est équivalent à ±5 % aux deux baselines (TOST), et KITTI à biais corrigé reste non concluant avec cinq séquences. **Conclusion.** Dans ce cadre, prédire R à partir d'indices de détection n'apporte pas de bénéfice pré-enregistré, pour le bruit de processus très élevé retenu sur la validation ; sur KITTI, le signe négatif repose sur une seule séquence de deux trajectoires (§6.3) ; l'effectif réduit (cinq unités par domaine), un bruit de processus Q élevé (optimum de validation au bord de la grille sur KITTI) et un biais de convention des boîtes KITTI limitent la portée de ce résultat. Aucune conclusion ne concerne l'usage embarqué.

# Abstract

**Background.** In Kalman-filter pedestrian tracking, the measurement covariance R is usually a global tuning constant. Making R depend on per-detection quality is an old idea, but its practical value in 2D image-plane tracking has, to our knowledge, not been established by a controlled, pre-registered evaluation. **Question.** Does a small MLP predicting two measurement variances from causal detection cues improve position error and calibration over a fixed R or a score-based R? **Methods.** Three constant-velocity Kalman filters share detections, motion model, Q and P₀; only R differs. Evaluation uses oracle-locked association on simulated scenes (hypothesis H2) and on five KITTI Tracking test sequences (hypothesis H1). Protocols, thresholds and tuning were frozen before test data were read; each test set was read once. **Results.** In heteroscedastic simulation the mean error is {{s_err3_fixed}} / {{s_err3_confidence}} / {{s_err3_learned}} px for fixed / confidence / learned R (gain {{h2_gain}} % against a 5 % threshold). On KITTI (degraded subset, {{h1_n_deg_traj}} trajectories) the errors are {{k_err_fixed}} / {{k_err_confidence}} / {{k_err_learned}} px; the learned model is worse. Neither H2 nor H1 is supported. **Conclusion.** Predicting R from detection cues yields no pre-registered benefit here; small samples, a very large process noise selected on validation and a KITTI box-convention bias limit the scope of the finding.

# 1. Introduction

Le suivi multi-objets par détection repose, dans la lignée de SORT [@bewley2016] et de Deep SORT [@wojke2017], sur un filtre de Kalman [@kalman1960] dont la covariance de mesure R traduit la confiance accordée à chaque détection. En pratique, R est souvent une constante, alors que la qualité d'une détection varie fortement avec l'occlusion, la taille apparente, le flou ou l'éclairage [@dollar2012]. Une covariance de mesure dépendant de la détection est plus informative si elle reflète réellement l'erreur ; elle est nuisible si elle est mal calibrée, car le gain de Kalman amplifie alors la confiance excessive. La question est d'autant plus ouverte que, dans une scène réelle, la « vérité » du centre d'un piéton dépend de conventions d'annotation.

Nous évaluons une question volontairement étroite : *dans un suivi 2D en pixels, prédire R par un petit réseau améliore-t-il, selon des seuils fixés avant le test, l'erreur de position et la calibration par rapport à deux références raisonnables ?* Les sorties sont des centres de boîtes en pixels ; rien n'est converti en mètres ni en vitesses physiques.

**Contributions.** (i) Un banc d'essai où un seul facteur varie (R), avec détections, Q, P₀ et modèle de mouvement strictement partagés, une covariance numériquement contrôlée et un traitement explicite des images sans détection. (ii) Un protocole pré-enregistré et scellé par empreintes (commit, hashes des points de contrôle, du split et des caches de détection), appliqué à deux domaines : simulation et KITTI. (iii) Deux résultats négatifs, rapportés avec leurs effectifs, dénominateurs et incertitudes, et accompagnés d'analyses complémentaires explicitement exploratoires. Nous ne revendiquons pas de nouveauté de principe : la prédiction de covariances de mesure à partir d'indices a des antécédents (§2).

# 2. Contexte scientifique et état de l'art

**Estimation adaptative des bruits.** L'identification des covariances de bruit d'un filtre de Kalman est ancienne [@mehra1970]. Les approches récentes apprennent tout ou partie du filtre : KalmanNet remplace le calcul du gain par un réseau récurrent pour des dynamiques partiellement connues [@revach2022] et une extension estime l'incertitude associée [@klein2022] ; le Backprop KF rend le filtre différentiable pour apprendre ses composantes de bout en bout, y compris des covariances de bruit d'observation prédites à partir d'images brutes en suivi visuel [@haarnoja2016] — un antécédent direct du principe testé ici. Une étude apparentée porte sur la quantification d'incertitude pour un bruit de mesure adaptatif dans le suivi d'objets par filtre de Kalman [@ulreich2024].

**Suivi par détection.** SORT [@bewley2016] associe par IoU et affectation hongroise [@kuhn1955] ; Deep SORT ajoute un descripteur d'apparence [@wojke2017] ; ByteTrack exploite les détections de faible score [@zhang2022] ; OC-SORT corrige les dérives du filtre pendant les occlusions [@cao2023] ; des bases 3D utilisent un filtre de Kalman simple [@weng2020] et des formulations probabilistes du suivi 3D ont été proposées [@chiu2021].

**Incertitude aléatoire apprise et calibration.** Estimer une variance dépendant de l'entrée par maximisation de la vraisemblance gaussienne remonte aux réseaux à sortie moyenne-variance [@nix1994] et sert de modèle d'incertitude aléatoire en vision [@kendall2017]. La log-vraisemblance négative est un score propre [@gneiting2007] ; la calibration des réseaux profonds est étudiée dans [@guo2017].

**Positionnement.** Ces travaux montrent que l'idée est plausible. Ils ne répondent pas à la question testée ici : un gain pré-enregistré, sur des détections figées d'un détecteur courant, en association contrôlée, en 2D pixels, face à une règle simple fondée sur le score. C'est cette lacune, et non la nouveauté du principe, que notre évaluation cible.

# 3. Problématique, question de recherche et hypothèses

**Problématique.** Mesurer, sans ambiguïté sur l'association ni sur les détections, la valeur ajoutée d'une covariance de mesure apprise.

**Question de recherche.** Dans un filtre de Kalman 2D à vitesse constante, une covariance de mesure prédite par réseau à partir d'indices causaux de la détection réduit-elle l'erreur de centre et l'écart à la couverture nominale 95 % par rapport à (A) un R fixe et (B) un R fonction du score ?

**Hypothèses** (seuils fixés a priori ; ce sont des choix de protocole, non des résultats établis).

- **H1 (primaire, données réelles).** Sur le sous-ensemble dégradé de séquences KITTI tenues à l'écart, l'erreur moyenne par séquence de (C) est inférieure d'au moins 5 % à celle de la meilleure baseline, l'écart de couverture 95 % est réduit d'au moins 2 points de pourcentage (pp), les deux IC bootstrap appariés à 95 % excluent 0 face aux deux baselines, et le taux d'images sans prédiction n'excède aucune baseline de plus de 2 pp. Moins de 5 séquences de test ou moins de 30 trajectoires dégradées : « insuffisant ».
- **H2 (secondaire, simulation).** Mêmes critères sur le scénario hétéroscédastique, avec 5 graines indépendantes.
- **H3 (diagnostique).** En suivi complet, l'IDF1 ne se dégrade pas de plus de 2 points et les changements d'identité ne s'aggravent pas.

# 4. Fondements théoriques

**Modèle.** État $x_t=[u,v,\dot u,\dot v]^\top$ (pixels, pixels/s), observation $z_t=[u,v]^\top$ :

$$x_{t}=F\,x_{t-1}+w_t,\qquad z_t=H\,x_t+\varepsilon_t,\qquad w_t\sim\mathcal N(0,Q),\ \varepsilon_t\sim\mathcal N(0,R_t).$$

La matrice $F$ est la transition à vitesse constante ; $Q$ suit le modèle d'accélération constante par morceaux, par axe, de variance $q$ (px²/s⁴) :

$$Q_{\text{axe}}=q\begin{pmatrix}\Delta t^4/4&\Delta t^3/2\\ \Delta t^3/2&\Delta t^2\end{pmatrix},\qquad \Delta t=0{,}1\ \text{s}.$$

**Mise à jour.** Avec $S_t=HP_{t|t-1}H^\top+R_t$ et le gain $K_t=P_{t|t-1}H^\top S_t^{-1}$ obtenu par résolution de Cholesky (jamais d'inverse explicite), la covariance est mise à jour sous forme de Joseph, symétrisée et vérifiée définie positive :

$$P_{t|t}=(I-K_tH)\,P_{t|t-1}\,(I-K_tH)^\top+K_tR_tK_t^\top.$$

En l'absence de détection, seule la prédiction est exécutée. Toute anomalie (pas de temps invalide, valeur non finie, matrice non définie positive) lève une erreur explicite.

**Score propre et calibration.** Pour une erreur de position $e_t$ et la covariance prédite $P^{\text{pos}}_t$, la log-vraisemblance négative bivariée et la distance de Mahalanobis valent

$$\mathrm{NLL}_t=\tfrac12\big(\log\det P^{\text{pos}}_t+e_t^\top (P^{\text{pos}}_t)^{-1}e_t+2\log 2\pi\big),\qquad d_t^2=e_t^\top (P^{\text{pos}}_t)^{-1}e_t .$$

Une image est « couverte » au niveau 95 % si $d_t^2\le\chi^2_{2,0{,}95}\approx 5{,}991$. L'**écart de couverture** est $|\hat c_{95}-0{,}95|$, exprimé en pp ; il pénalise de façon symétrique sur- et sous-couverture.

# 5. Matériels et méthodes

## 5.1 Architecture du modèle et comparateurs

La Figure 1 résume le banc d'essai. Les trois comparateurs diffèrent **uniquement** par $R_t$ :

- **(A) R fixe** : $R=\sigma^2 I$.
- **(B) R confiance** : $R_t=\big(\sigma_0(1+g(1-s_t))\big)^2 I$, $s_t$ étant le score de détection.
- **(C) R appris** : MLP à deux couches cachées de 32 unités ($\tanh$) produisant $a_t\in\mathbb R^2$ ; $r_{j}=r_{\min,j}+(r_{\max,j}-r_{\min,j})\,\sigma(a_{t,j})$ et $R_t=\mathrm{diag}(r)$. Les bornes, calculées sur les seuls résidus d'entraînement, valent $r_{\min}=\max(0{,}25;\,0{,}1\,\mathrm{med}(e^2))$ et $r_{\max}=\max(2\,q_{99}(e^2),\,10\,r_{\min})$ ; elles garantissent $R_t$ symétrique définie positive sans réparation. Les entrées sont le score, la largeur et la hauteur relatives de la boîte, la position relative du centre, la netteté (variance du laplacien) et la luminosité ; elles sont normalisées par des statistiques d'entraînement figées. La perte est la log-vraisemblance gaussienne $\tfrac12(\log\det R+e^\top R^{-1}e)$ des résidus détection − vérité, moyennée par séquence puis entre séquences ; optimiseur Adam [@kingma2015] (taux d'apprentissage $10^{-3}$, décroissance de poids $10^{-4}$, au plus 300 époques, arrêt anticipé de patience 25 sur la validation), cinq initialisations (graines 11, 23, 37, 53, 71), entraînement sur GPU avec PyTorch [@paszke2019].

![](../../figures/png/fig_architecture_fr.png){width=100%}

*Figure 1. Architecture du banc d'essai. Les trois filtres reçoivent les mêmes détections et partagent F, H, Q et P₀.*

## 5.2 Détections, association et suivi

Sur KITTI, le détecteur est un Faster R-CNN [@ren2017] ResNet-50 [@he2016] FPN [@lin2017] préentraîné sur COCO [@lin2014] (poids torchvision figés, empreinte SHA-256 `258fb6c6…ac384`), classe « personne », seuil de score 0,3, mis en cache avec empreinte ; les trois méthodes lisent le même cache. L'**association verrouillée** (diagnostique, jamais présentée comme opérationnelle) attribue chaque détection à l'identité vérité par IoU ≥ 0,5 et affectation hongroise [@kuhn1955] ; elle isole l'estimation de l'effet de l'association. Un **suivi en ligne** sans vérité terrain (IoU et portes de Mahalanobis, affectation hongroise, mort après 5 prédictions consécutives) sert au diagnostic H3.

## 5.3 Protocole expérimental

*Pré-enregistrement et scellement.* Les seuils, métriques, règles de décision, graines et grilles de réglage sont consignés dans un journal daté avant l'exécution. Le protocole (configurations, empreintes des points de contrôle, du split et des caches) est validé dans Git avant la lecture du test ; l'outil d'évaluation refuse de s'exécuter si les empreintes ou l'arbre `configs/` diffèrent. Les empreintes et commits sont donnés en §14.

*Réglage.* Sur la validation seulement : Q, P₀, σ (A) et (σ₀, g) (B) par recherche sur grille, au critère de la NLL de position en association verrouillée ; puis Q et P₀ sont figés pour les trois méthodes. En simulation, l'optimum de Q se trouvait au bord de la grille lors de deux réglages successifs ; la grille a été étendue deux fois avant le scellement (jusqu'à 30 000), après quoi l'optimum est intérieur (Q = 3 000). Sur KITTI, l'optimum est au bord de la grille (Q = 30 000) ; la valeur a été conservée conformément au pré-enregistrement (mêmes grilles). Cette limite est discutée aux §8 et §10.

*Éligibilité.* Une trajectoire est évaluée si sa boîte vérité mesure au moins 25 px de haut sur au moins 5 images consécutives et si elle a au moins une détection appariée ; seules les images éligibles comptent.

## 5.4 Jeux de données

**Simulation.** Générateur original (sans média tiers) : un état latent de qualité $q_t$ (AR(1), moyenne 0,7) pilote le bruit caché, $\sigma_t=\sigma_0(1+\text{gain}\,(1-q_t))$, et les indices observables (score, netteté, luminosité). Neuf scénarios : bruit faible, bruit fort, hétéroscédastique (primaire : 150 images, 3 piétons, $\sigma_0=2$ px, gain 4), pertes de détection 10 % et 30 %, occlusions courtes et longues, sauts de mouvement, faux positifs avec croisement. Graines : entraînement 1001–1012, validation 2001–2004, test 11, 23, 37, 53, 71. Par construction, les indices *peuvent* informer sur le bruit : ce banc favorise la méthode (B) comme (C) et sert de contrôle de plausibilité.

**KITTI Tracking** [@geiger2012]. Les 21 séquences d'entraînement annotées de la caméra gauche (licence CC BY-NC-SA 3.0, aucune donnée redistribuée), classe piéton, 10 Hz supposé. Le split initial, calculé sur les seuls identifiants, s'est révélé inexploitable à l'audit des effectifs (quatre séquences de test utilisables, 23 trajectoires d'entraînement). Il a été **amendé avant toute métrique de méthode**, à partir de comptages seulement : les séquences sans piéton éligible sont écartées, les autres stratifiées en « riches » (≥ 9 trajectoires) et « légères », puis réparties par tri d'empreintes. Le résultat (Tableau 1) a été accepté sans nouveau tirage. Il s'agit de séquences d'entraînement du benchmark : les scores ne sont pas des scores officiels KITTI.

{{tab_split}}

: Tableau 1. Split KITTI amendé (`splits_v2`, empreinte SHA-256 `38798f21…09f61`). Trajectoires éligibles = hauteur ≥ 25 px sur ≥ 5 images consécutives.

## 5.5 Métriques et analyse statistique

Agrégation images → trajectoire → séquence (moyennes non pondérées). Métriques : erreur de centre moyenne (px), couverture à 50/80/95 %, écart de couverture (pp), NLL bivariée, taux d'images sans prédiction avec dénominateurs. Sous-ensembles : *dégradé* (occlusion KITTI ≥ 2 ou score < seuil fixé sur validation ; en simulation, occlusion simulée ou score < 0,6) et *normal*. L'unité d'analyse est la séquence (KITTI) ou la scène (simulation) ; le score du modèle appris est la moyenne des cinq initialisations. L'incertitude est un bootstrap apparié percentile (B = 10 000, graine 20261202) de la moyenne des différences par unité. **Avec cinq unités ces intervalles sont peu fiables** ; nous les complétons, de façon post hoc et exploratoire, par un test de permutation exact par inversion de signes, dont la plus petite valeur p bilatérale atteignable est {{pmin}}. Suivi en ligne : IDF1 [@ristani2016] et changements d'identité ; HOTA [@luiten2021] et les métriques CLEAR [@bernardin2008] ne sont pas implémentés. Le bootstrap suit [@efron1979].

# 6. Résultats

Les valeurs proviennent exclusivement des exports des runs de test scellés : simulation `6c1c41e33bf46acb`, KITTI `e7ff2fb0c26c32e2`.

## 6.1 Simulation (H2)

Sur le scénario hétéroscédastique ({{sim_all_frames}} images éligibles par méthode, 5 scènes), l'erreur moyenne est de {{s_err3_fixed}} px (R fixe), {{s_err3_confidence}} px (R confiance) et {{s_err3_learned}} px (R appris). La réduction d'erreur de l'appris (positive : l'appris est meilleur) face à la meilleure baseline (confiance) est de {{h2_diff_confidence}} px, IC 95 % {{h2_ci_confidence}} (inclut 0) ; face à R fixe elle est de {{h2_diff_fixed}} px, IC {{h2_ci_fixed}}. Le gain relatif sur la meilleure baseline est de {{h2_gain}} % (seuil 5 %) et l'amélioration de l'écart de couverture de {{h2_gap_impr}} pp (seuil +2 pp). **H2 n'est pas soutenue.** Le sous-ensemble dégradé de ce scénario ({{sim_deg_frames}} images, exploratoire) donne {{sd_err_fixed}} / {{sd_err_confidence}} / {{sd_err_learned}} px, soit un gain de {{h2d_gain}} % : non soutenue. Hors scénario hétéroscédastique (40 unités) le gain est de {{h2_nonhetero_gain}} % ; sur l'ensemble des 45 unités, de {{h2_pooled_gain}} %. La dispersion de l'erreur entre les cinq initialisations du réseau est faible (écart-type {{sim_seed_std}} px). Parmi les ablations exploratoires, l'erreur est de {{abl_err_abl_noimage}} px sans netteté ni luminosité, {{abl_err_abl_noscore}} px sans score et {{abl_err_abl_const}} px pour un R appris constant, ce dernier présentant le plus petit écart de couverture ({{abl_gap_abl_const}} pp contre {{abl_gap_learned}} pp pour le modèle complet).

## 6.2 KITTI (H1)

{{tab_main}}

: Tableau 2. Résultats principaux (moyenne non pondérée sur les unités ; couverture = fraction ; écart en pp ; manques = images éligibles sans prédiction). Unités : 5 scènes (simulation), 5 séquences de test (KITTI).

Sur le sous-ensemble dégradé ({{h1_n_deg_traj}} trajectoires dégradées, condition d'effectif ≥ 30 remplie de justesse), l'erreur moyenne par séquence est de {{k_err_fixed}} px (R fixe), {{k_err_confidence}} px (confiance) et {{k_err_learned}} px (appris). La réduction d'erreur de l'appris (positive : l'appris est meilleur) vaut {{h1_diff_fixed}} px face à R fixe (IC 95 % {{h1_ci_fixed}}) et {{h1_diff_confidence}} px face à « confiance » (IC {{h1_ci_confidence}}) ; le signe négatif indique que l'appris est moins bon. Le gain face à la meilleure baseline est de {{h1_gain}} % et l'amélioration de l'écart de couverture de {{h1_gap_impr}} pp. **H1 n'est pas soutenue** : effectif suffisant selon le critère pré-enregistré, seuils non atteints. Sur toutes les images (exploratoire), les erreurs sont de {{ka_err_fixed}} / {{ka_err_confidence}} / {{ka_err_learned}} px. Le suivi en ligne (H3, diagnostique) ne se dégrade pas : ΔIDF1 = {{kitti_h3_idf1_fixed}} face à R fixe et {{kitti_h3_idf1_confidence}} face à « confiance » ; commutations d'identité par séquence : {{kitti_h3_sw_fixed}} et {{kitti_h3_sw_confidence}}.

![](../../figures/png/fig_results_kitti_fr.png){width=100%}

*Figure 2. KITTI, test, sous-ensemble dégradé. Points : séquences ; traits gris : appariements ; losange et barre : moyenne et IC 95 % bootstrap (n = 5, peu fiable).*

{{tab_kitti_seq}}

: Tableau 3. KITTI, test, sous-ensemble dégradé : erreur par séquence. La séquence 0010 compte deux trajectoires et fait varier l'erreur de l'appris selon l'initialisation (écart-type {{kx_seed_sd_deg}} px sur ce sous-ensemble ; {{kitti_seed_std_0010}} px sur toutes les images).

![](../../figures/png/fig_results_sim_fr.png){width=100%}

*Figure 3. Simulation hétéroscédastique, test : erreur et écart de couverture par scène.*

## 6.3 Analyses complémentaires (exploratoires, post hoc)

**Permutation exacte.** Le Tableau 4 rapporte des tests exacts par inversion de signes sur les différences appariées d'erreur.

 {{tab_perm}}

: Tableau 4. Test de permutation exact par inversion de signes sur les différences appariées d'erreur (baseline − appris ; positif = appris meilleur). Avec n = 5, la plus petite valeur p bilatérale atteignable est {{pmin}}.

En simulation, l'appris fait mieux que R fixe sur les cinq scènes (p bilatéral = {{ds_p_err_fixed}}, valeur minimale atteignable avec cinq unités) mais pas mieux que la règle « confiance » (p = {{ds_p_err_confidence}}). Sur KITTI, aucune comparaison n'approche une différence en faveur de l'appris.

**Sensibilité à Q (validation seulement).** Pour cinq valeurs de Q, les baselines sont ré-réglées sur la validation et le réseau est inchangé (Figure 4). Sur la validation, l'appris a l'erreur la plus basse pour {{sens_k_wins_err}} valeurs de Q sur {{sens_nq}} (KITTI) et {{sens_s_wins_err}} sur {{sens_nq}} (simulation hétéroscédastique), mais sa calibration est moins bonne aux Q faibles : écart de couverture de {{sens_k_3_gap_learned}} pp contre {{sens_k_3_gap_fixed}} (R fixe) à Q = 3 sur KITTI. À Q = 30 000 sur KITTI, l'erreur de validation est de {{sens_k_30000_err_fixed}} / {{sens_k_30000_err_confidence}} / {{sens_k_30000_err_learned}} px (fixe / confiance / appris), alors que sur le test (toutes images) elle est de {{ka_err_fixed}} / {{ka_err_confidence}} / {{ka_err_learned}} px : l'avantage de validation ne se transfère pas.

![](../../figures/png/fig_sensitivity_q_fr.png){width=100%}

*Figure 4. Sensibilité à Q sur la validation (KITTI : 3 séquences ; simulation hétéroscédastique : 4 graines). Baselines ré-réglées dans l'échantillon (biais en leur faveur).*

**Biais de convention de boîte.** Sur les {{res_n}} résidus détection − vérité d'*entraînement* KITTI, la moyenne est de ({{res_mean_u}} ; {{res_mean_v}}) px, l'écart-type de ({{res_std_u}} ; {{res_std_v}}) px, la norme quadratique moyenne de {{res_rms_total}} px, ramenée à {{res_rms_after_removing_mean}} px après retrait de la moyenne (Figure 5). Une partie substantielle de l'erreur est donc structurelle, hors de portée d'une variance de mesure.

![](../../figures/png/fig_residuals_kitti_train_fr.png){width=100%}

*Figure 5. Résidus détection − vérité, entraînement KITTI. Trait rouge : moyenne.*

**Dépendance à une séquence et ablations KITTI (exploratoire, post hoc).** La séquence 0010 ne compte que 13 images dégradées (deux trajectoires) mais pèse un cinquième de la moyenne non pondérée, et l'appris y est mauvais. Sans elle, la différence appris − fixe devient {{kx_loo_fixed}} px et appris − confiance {{kx_loo_conf}} px sur le sous-ensemble dégradé (négatif : l'appris est meilleur), alors que retirer toute autre séquence dégrade l'appris de 1,5 à 2,1 px. Le signe du résultat KITTI dépend donc d'une seule séquence et ne doit pas être lu comme une preuve que l'appris est moins bon. Les ablations KITTI (sous-ensemble dégradé) donnent {{kx_abl_const_deg}} px pour la variance apprise constante, {{kx_abl_noimage_deg}} px sans indices image et {{kx_abl_noscore_deg}} px sans score, contre {{k_err_learned}} px pour le modèle complet : la variance constante est meilleure que toutes les baselines ({{k_err_fixed}} et {{k_err_confidence}} px), c'est-à-dire que les indices n'aident pas sur KITTI.

## 6.4 Extensions pré-spécifiées (E1–E3, exécutées après la revue interne)

Pour répondre aux limites soulevées par la revue interne, trois extensions ont été spécifiées dans `docs/protocole-extensions.md` et commitées *avant* exécution (commits `22927e0` et `eebf416`). Elles ne remplacent pas les décisions scellées sur H1 et H2.

**E1 — plus de graines en simulation.** Avec les modèles et réglages scellés, 60 graines nouvelles (3001–3060, disjointes de l'entraînement, de la validation et du test) du scénario hétéroscédastique ({{e1_frames}} images éligibles par méthode) donnent des erreurs moyennes de {{e1_err3_fixed}}, {{e1_err3_confidence}} et {{e1_err3_learned}} px (fixe, confiance, appris). Les différences appariées (baseline − appris ; positif : l'appris est meilleur) valent {{e1_diff_fixed}} px face à R fixe (IC bootstrap à 95 % {{e1_ci_fixed}}) et {{e1_diff_confidence}} px face à R confiance (IC {{e1_ci_confidence}}). Le gain face à la meilleure baseline est de {{e1_gain}} % et la variation de l'écart de couverture de {{e1_gapimpr}} pp : **H2 n'est pas soutenue avec {{e1_n}} unités non plus**. Sur le sous-ensemble dégradé (exploratoire), l'appris est meilleur que R fixe de {{e1d_diff_fixed}} px (IC {{e1d_ci_fixed}}) et proche de la règle « confiance » ({{e1d_diff_confidence}} px, IC {{e1d_ci_confidence}}) ; les écarts de couverture dégradés sont de {{e1d_gap_fixed}} / {{e1d_gap_confidence}} / {{e1d_gap_learned}} pp.

**E2 — tests d'équivalence (TOST).** La marge a été fixée à ±5 % de l'erreur moyenne de la baseline comparée (±2 pp pour l'écart de couverture), α = 0,05 (Tableau 5). Avec 60 graines, l'appris est *équivalent* à ±5 % aux deux baselines sur l'erreur toutes images (IC à 90 % face à R fixe {{e1_tost_ci_fixed}} px, marge {{e1_tost_m_fixed}} px ; face à R confiance {{e1_tost_ci_confidence}} px, marge {{e1_tost_m_confidence}} px). Les données excluent donc un gain de 5 % ou plus : c'est l'affirmation positive d'un petit effet, non une simple absence de significativité. Sur le sous-ensemble dégradé, l'appris est meilleur que R fixe au-delà de la marge et équivalent à la règle « confiance ». Avec cinq unités (simulation scellée et KITTI), la plupart des verdicts sont non concluants, comme attendu vu la faible puissance.

{{tab_tost}}

: Tableau 5. Tests d'équivalence (TOST, α = 0,05) sur les différences appariées d'erreur (baseline − appris, px) ; équivalence si l'IC à 90 % est inclus dans ± marge (± 5 % de l'erreur moyenne de la baseline). Les résultats à n = 5 sont pour la plupart non concluants.

![](../../figures/png/fig_equivalence_e1_fr.png){width=100%}

*Figure 6. E1 : différences appariées d'erreur par graine (baseline − appris, 60 graines). Bande verte : marge d'équivalence ±5 % de l'erreur moyenne de la baseline ; rouge : moyenne et IC à 90 %. Les deux intervalles sont dans la bande.*

**E3 — correction du biais avant le test.** Le résidu moyen d'entraînement (détection − vérité terrain), ({{e3_bu}} ; {{e3_bv}}) px sur {{e3_nres}} appariements, a été estimé sur l'entraînement seul puis retranché à chaque boîte détectée pour toutes les méthodes ; réglages et MLP ont été refaits sur l'entraînement et la validation corrigés (Q = {{e3_q}}, σ fixe = {{e3_sigma_fixed}} px, (σ₀ ; g) = {{e3_conf}}, seuil de dégradation {{e3_thr}}). Le test KITTI ayant déjà été lu une fois, il s'agit d'une seconde passe exploratoire. Sur le sous-ensemble dégradé ({{e3_ndeg}} trajectoires), les erreurs sont de {{e3d_err_fixed}} / {{e3d_err_confidence}} / {{e3d_err_learned}} px, et de {{e3_err_fixed}} / {{e3_err_confidence}} / {{e3_err_learned}} px sur toutes les images. L'appris reste derrière la meilleure baseline (gain {{e3d_gain}} %, variation de l'écart de couverture {{e3d_gapimpr}} pp), et toutes les comparaisons sont non concluantes (Tableau 5 ; IC bootstrap face à R fixe {{e3d_ci_fixed}} px). Sans la séquence 0010, les différences appris − fixe et appris − confiance valent {{e3_loo_fixed}} et {{e3_loo_conf}} px. La correction n'a pas réduit les erreurs moyennes par séquence des baselines par rapport à l'exécution non corrigée ({{k_err_fixed}} / {{k_err_confidence}} px pour fixe et confiance sur le sous-ensemble dégradé) : le biais n'explique donc pas à lui seul le résultat KITTI ; avec cinq séquences, la question reste ouverte.

# 7. Analyse des résultats

Trois constats se dégagent. (1) Le réseau n'apporte pas de gain pré-enregistré en simulation, alors que le banc est construit pour que les indices soient informatifs ; une explication possible, non testée, est que la règle fondée sur le score capte déjà l'essentiel de l'information utilisable. (2) Sur KITTI, l'appris est moins bon que les deux baselines en erreur moyenne par séquence, sans que les intervalles, très larges, excluent l'égalité. (3) Les écarts de couverture restent élevés pour toutes les méthodes sur KITTI ; la comparaison des méthodes pourrait être dominée par la structure du biais de détection plutôt que par la variance prédite (interprétation non testée, voir §8).

# 8. Discussion scientifique

**Pourquoi ce résultat ?** Nous ne pouvons pas le déterminer ; nous formulons des hypothèses *non testées* sur le test et signalons ce que les analyses exploratoires suggèrent. (a) Un Q élevé (3 000 en simulation ; 30 000 sur KITTI, au bord de la grille) rend le filtre proche de la mesure brute et réduit l'influence de R ; la sensibilité à Q sur la validation montre pourtant un avantage en erreur de l'appris à la plupart des valeurs de Q, qui ne se transfère pas au test : la validation (3 séquences) est trop petite pour départager une vraie amélioration d'un ajustement à ces séquences, d'autant que l'arrêt anticipé y utilise les mêmes données. (b) Un biais constant de convention des boîtes (≈ {{res_mean_u}} px en $u$) n'est pas corrigeable par R. (c) Avec cinq unités, la puissance est faible : l'absence de significativité ne prouve pas l'absence d'effet ; avec 60 graines de simulation (E1, E2), l'équivalence à ±5 % est établie, mais pas sur KITTI.

**Lecture prudente.** Le résultat est « non soutenue avec incertitude », non « effet nul ». Les gains observés en simulation face à R fixe ({{h2_diff_fixed}} px, cinq scènes sur cinq) suggèrent qu'une dépendance de R aux indices aide par rapport à une constante, mais pas par rapport à une règle simple.

# 9. Comparaison avec les travaux existants

Nos résultats ne contredisent pas les travaux qui apprennent des composantes du filtre [@revach2022; @haarnoja2016] ou qui adaptent le bruit de mesure [@ulreich2024] : ceux-ci portent sur d'autres cadres (dynamiques partiellement connues, 3D, métriques et jeux différents) et nous n'avons pas reproduit leurs méthodes. Le point nouveau, limité, est un test pré-enregistré, contrôlé en 2D pixels, face à une règle de confiance fondée sur le score, dans lequel l'avantage ne se manifeste pas. Aucune comparaison chiffrée avec la littérature n'est donnée, les protocoles n'étant pas alignés.

Le tableau 6 situe cette étude par rapport aux travaux les plus proches. Les caractérisations sont prudentes, fondées sur les titres et résumés des articles cités, et ne reproduisent pas leurs résultats.

| Travail | Composante apprise | Sortie utilisée par le filtre | Cadre | Comparaison à une règle fondée sur le score |
|---|---|---|---|---|
| Mehra [@mehra1970] | aucune (estimation adaptative) | covariances de bruit | systèmes linéaires | sans objet |
| KalmanNet [@revach2022] | gain (RNN) | gain de Kalman | dynamiques partiellement connues | non étudié |
| Klein et al. [@klein2022] | réseau de gain et incertitude | incertitude d'état | filtrage guidé par les données | non étudié |
| Backprop KF [@haarnoja2016] | modèles de bruit, de bout en bout | bruit de mesure et de processus | estimation d'état par vision | non étudié |
| Ulreich et al. [@ulreich2024] | bruit de mesure adaptatif | bruit de mesure | suivi 3D | non détaillé ici |
| SORT, Deep SORT, ByteTrack, OC-SORT [@bewley2016; @wojke2017; @zhang2022; @cao2023] | aucune | bruit fixe (score utilisé pour l'association) | suivi multi-objets 2D | sans objet |
| AB3DMOT, Chiu et al. [@weng2020; @chiu2021] | aucune ou probabiliste | covariances fixes ou estimées | suivi 3D | non détaillé ici |
| Kendall et Gal [@kendall2017] ; Nix et Weigend [@nix1994] | régression de variance | variance prédictive | régression, vision | sans objet |
| **Cette étude** | R diagonale depuis les caractéristiques de détection (MLP) | R seulement ; Q, P0, détecteur partagés | 2D pixels, simulation et KITTI | oui, protocole scellé |

: Tableau 6. Travaux voisins comparés à cette étude. « Non étudié » et « non détaillé ici » signifient que nous n'avons pas vérifié le point, non que le travail en soit dépourvu.

# 10. Limites de l'étude

Cinq unités par domaine dans le protocole scellé (E1 a utilisé 60 graines de simulation, mais KITTI reste à cinq séquences) ; Q choisi sur la NLL de position alors que le critère de résultat est l'erreur, et, en simulation, l'erreur de validation seule aurait favorisé Q = 300 plutôt que 3 000 ; grille de Q étendue deux fois en simulation mais pas sur KITTI, où l'optimum est au bord, de sorte que le filtre reproduit presque les détections brutes et que l'effet de R est atténué par construction ; modèle à vitesse constante dans le plan image ignorant le mouvement propre, qui explique plausiblement ce Q élevé ; bootstrap percentile sur cinq valeurs, dont l'intervalle est borné par l'étendue des données (d'où le test de permutation exact) ; sous-ensemble « dégradé » de H1 qui contient toutes les trajectoires de test ; trois séquences de validation ; un seul détecteur ; association verrouillée par oracle ; vitesse vérité par différence finie (non rapportée) ; HOTA non implémenté ; seuil de dégradation KITTI si élevé que toutes les trajectoires de test sont « dégradées » ; Q au bord de la grille sur KITTI ; biais de convention des boîtes (une correction avant test, E3, n'a pas changé le verdict, avec cinq séquences) ; un seul générateur de simulation dont les indices sont informatifs par construction ; checkpoints GPU non reproductibles bit à bit.

# 11. Menaces à la validité

*Interne* : réglage et arrêt anticipé sur la même validation ; baselines ré-réglées dans l'échantillon dans l'analyse de sensibilité ; plusieurs sous-ensembles (seul le sous-ensemble primaire est confirmatoire). *De construction* : définition du « dégradé » ; écart de couverture symétrique ; erreur mesurée contre une vérité qui est une annotation. *Externe* : séquences d'entraînement du benchmark KITTI, une caméra, une cadence supposée de 10 Hz ; généralisation non évaluée. *De conclusion* : faible puissance, IC bootstrap fragiles à n = 5, comparaisons multiples. *Reproductibilité* : GPU non déterministe ; relancer l'entraînement invalide le scellement.

# 12. Perspectives de recherche

Hypothèses nouvelles, non rétroactives : (i) corriger le biais de convention de boîte avant d'estimer R ; (ii) Q dépendant du régime de mouvement ; (iii) plus de séquences et un autre jeu pour accroître la puissance ; (iv) association en ligne et HOTA ; (v) loi de variance plus riche (non diagonale, queues lourdes).

# 13. Conclusion

Dans ce banc d'essai contrôlé, un R prédit par réseau à partir d'indices de détection n'améliore pas, selon des seuils pré-enregistrés, l'erreur ni la calibration par rapport à R fixe ou à une règle de confiance : H2 (simulation) et H1 (KITTI) ne sont pas soutenues. L'effectif et les limites ci-dessus interdisent de conclure à l'absence d'effet en général. Aucune conclusion ne concerne un usage embarqué.

# 14. Disponibilité du code et des données

Code, configurations, journal de recherche et scripts de génération : dépôt du projet (`adas-incertitude-suivi`). Protocole simulation scellé au commit `04886c9158a376fdb80a9d24634ab98fdde19e69` ; protocole KITTI scellé au commit `d3bfd3a`. Exports : `paper/tables/` (SHA-256 du CSV brut de simulation `d1225d95…0ddf`, de KITTI `09062235…e303`). Protocole des extensions (`docs/protocole-extensions.md`, commit `22927e0`) et exports bruts `publication/tables/e1_*`, `e3_*`. Points de contrôle (≈ 10 ko) et empreintes : `publication/supplementary-materials/`. Les données KITTI ne sont pas redistribuées (CC BY-NC-SA 3.0) et doivent être téléchargées séparément. Les figures et tableaux sont régénérés par `publication/scripts/`.

# 15. Financement et conflits d'intérêts

**Financement et conflits d'intérêts** : aucun financement ; aucun conflit d'intérêts.

**Contribution de l'auteur** (CRediT) : Blek Gedeon — conception, supervision, validation, rédaction (révision), responsabilité de l'ensemble du contenu.

**Déclaration sur l'usage d'outils d'intelligence artificielle** : l'assistant d'IA générative Claude (Anthropic) a assisté la mise en œuvre du code, l'exécution des analyses, la recherche et la vérification bibliographique et la rédaction du manuscrit sous la direction de l'auteur. Conformément aux recommandations éditoriales usuelles, un outil d'IA n'est pas auteur : il ne peut assumer la responsabilité du contenu. L'auteur a relu l'ensemble et en assume seul la responsabilité ; les résultats proviennent d'exécutions traçables (§14).

# Références {-}

::: {#refs}
:::

# Annexe A. Résultats de simulation par scénario {-}

{{tab_sim_scen}}

: Tableau A1. Simulation, test : erreur moyenne par scénario et méthode (toutes images, 5 scènes par scénario).

# Annexe B. Hyperparamètres et réglages {-}

{{tab_hyper}}

: Tableau B1. Réglages retenus du suivi (choisis sur la validation par NLL de position ; test non utilisé).

{{tab_grids}}

: Tableau B2. Grilles de recherche, entraînement, graines et réglages statistiques. La grille de Q atteint son bord supérieur (30 000) sur KITTI ; en simulation elle avait été étendue deux fois avant le scellement.

# Annexe C. Pseudo-code {-}

```text
Algorithm 1 — Kalman step with measurement covariance R_t (px, px/s)
input : state (x, P) at t-1 ; dt ; detection z_t (or none) ; R provider
x- <- F(dt) x ;  P- <- F P F^T + Q(dt, q)                     # constant-velocity prediction
if no detection : (x, P) <- (x-, P-) ; return                  # prediction only, flagged
R_t <- provider(features of z_t)                               # fixed | confidence | learned MLP
S <- H P- H^T + R_t ; check S symmetric positive definite      # no silent repair
K <- solve(S, H P-)^T via Cholesky                             # no explicit inverse
x <- x- + K (z_t - H x-)
P <- (I - K H) P- (I - K H)^T + K R_t K^T                      # Joseph form, symmetrise, SPD check

Algorithm 2 — Protocol (one domain)
1  split data into train / validation / test (test sealed)
2  tune Q, P0, sigma (fixed R), (sigma0, g) (confidence R) on validation by position NLL, locked association
3  train MLP on train residuals (NLL averaged per sequence), early stopping on validation, 5 seeds
4  write thresholds and hashes (config, checkpoints, split, detections); commit            <- seal
5  evaluate the 3 methods on test with identical detections, Q, P0; locked association (oracle, diagnostic)
6  per unit (scene/sequence): mean error, coverage 50/80/95 %, NLL, miss rate; learned = mean over 5 seeds
7  decision: gain >= 5 % vs best baseline, gap improvement >= 2 pp, paired bootstrap CIs exclude 0, miss <= +2 pp
8  labelled extras: exact permutation, TOST equivalence, leave-one-sequence-out
```
