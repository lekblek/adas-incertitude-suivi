# Journal de recherche

## 2026-12-02 — Conception initiale

**État** : documents et protocole proposés avant implémentation. Aucun run, aucune validation scientifique, aucun jeu de données téléchargé et aucun score de méthode. La version 1 du protocole devra être scellée par hash Git au début du travail. Références consultées dans `17-bibliographie.md`. Décisions et inconnues : `00-index-et-decisions.md` et `16-registre-hypotheses.md`.

## Modèle pour une nouvelle entrée

```text
Date/heure UTC :
Phase et auteur :
Question / décision :
Type : prévu | pré-test | post-test exploratoire | incident
Fichiers et versions / git SHA :
Dataset, split, modèle, cache détecteur et hashes :
Commandes réellement exécutées et sorties :
Résultats observés (ou « aucun ») :
Critères de sortie et preuves :
Limites / échecs / action suivante :
```

Ne pas remplacer les entrées antérieures : ajouter une nouvelle entrée datée. Un amendement après consultation du jeu test ne devient pas confirmatoire.

---

## 2026-12-02 — Phase 00 : environnement + revue de cohérence (type : pré-test)

**Environnement mesuré** : Windows 11, i9-13980HX, 31,6 Go RAM, RTX 4070 Laptop 8 Go (pilote 595.79), ~116 Go libres. Python système 3.14 ; **choix : Python 3.12.10** (venv `.venv`) pour la compatibilité large des roues PyTorch/SciPy ; Node 24.22.3, npm 11.19.1, Git 2.56.1. PyTorch 2.11.0+cu128 installé, CUDA disponible. Dépendances gelées dans `backend/requirements-lock.txt`.

**Revue de cohérence de la documentation (avant toute expérience ; aucun critère ne dépend d'un résultat)** :

- **C1 – H1, « meilleur des deux comparateurs »** (doc 03) : le texte demande à la fois un meilleur comparateur par métrique et deux IC positifs face aux deux baselines. Lecture retenue (la plus stricte, sans sélection post hoc) : H1 exige, pour **chacune** des deux baselines (fixe, confiance) et **chacune** des deux métriques (erreur, écart de couverture), effet ≥ seuil (5 % / 2 pp face au *meilleur* des deux par métrique) et IC 95 % appariés excluant zéro dans le sens favorable. Les seuils de taille d'effet sont évalués face à la meilleure baseline de la métrique ; les IC face aux deux.
- **C2 – Split 12/4/5 « par hachage »** (doc 09) : un hachage seul ne garantit pas les effectifs. Règle : trier les 21 séquences par `sha256("20261202:"+id)`, 5 premières = test, 4 suivantes = validation, 12 restantes = train. Sans lecture d'aucune GT. Décrite dans le code de la phase 06.
- **C3 – Graines** : `11,23,37,53,71` servent de graines de simulation (scénarios) et de graines d'initialisation du MLP ; rôles distincts, simulation et apprentissage ne partagent jamais de données.
- **C4 – Confiance du détecteur** : comme la confiance (score) est nécessaire à `R_conf` et à `R_learned`, la phase 03 devra produire un score ; l'étiquette `occluded` ne sert qu'à l'évaluation (doc 04/10).
- **C5 – Fenêtre de couverture** : la couverture évalue `P+` (a posteriori) tandis que le MLP est entraîné sur la covariance de l'erreur de détection (doc 05). Ce décalage est une limite assumée : la calibration de `P` dépend aussi de `Q`, fixé sur validation.
- **C6 – Vitesse** : « sans accès GT » pour le suivi en ligne ; l'évaluation par vitesse n'est faite qu'en simulation.

**Commandes réellement exécutées** : voir `docs/preuve-phases/phase-00.md`.

## 2026-12-02 — Phase 01 simulateur (type : prévu)
Simulateur implémenté, 8 tests verts, hashes reproductibles (voir `docs/preuve-phases/phase-01.md`). Aucun résultat scientifique. Rappel : q_t latent relie bruit et indices observables ; hypothèse favorable au modèle appris, à signaler dans l'article.

## 2026-12-02 — Phase 02 filtres (type : prévu)
Kalman (Joseph, Cholesky, erreurs explicites), providers `fixed` et `confidence`, moteur commun locked/online, évaluation de base (dénominateurs, miss_rate, couverture 50/80/95, NLL), CLI `run`. 22 tests verts. Run de fumée non réglé sans portée scientifique (voir phase-02.md).

## 2026-12-02 — Phase 03 détecteur (type : pré-test, décision)
Décision : détecteur gelé = torchvision Faster R-CNN R50-FPN COCO_V1, personne, seuil 0,3 ; cache unique par séquence, hashé. Chaîne validée sur images synthétiques (0 détection, non représentatif). Piétons réels : attente de KITTI. Statut « partiellement terminée ».

## 2026-12-02 — Phase 04 API (type : prévu)
API v1 implémentée et testée (33 tests), OpenAPI exporté. Correction trouvée en test : collision de clés `mode` dans tracks.jsonl (association vs état) → clé `association`. Aucun résultat scientifique.

## 2026-12-02 — Réordonnancement 05 ↔ 07/08/09 sur simulation (type : pré-test, décision)
Décision : exécuter 07 (R appris), 08 (comparaisons) et 09 (statistiques) sur **simulation** avant la phase 05 (Angular), car (i) 06 est bloquée par l'accès KITTI, (ii) 05 n'est pas un prérequis technique de 07–09. Phase 05 sera faite ensuite. Aucun critère du protocole n'est modifié.

**Pré-enregistrement du protocole de simulation (avant toute évaluation)** :
- Graines disjointes : entraînement 1001–1012, validation 2001–2004, évaluation (équivalent du « test » de simulation, H2) 11, 23, 37, 53, 71. Scénarios : les 9 du protocole 10.
- Réglage sur validation uniquement : (a) Q et P0 : grille choisie en minimisant la NLL de `P_position` du comparateur A (R fixe) ; puis fixés pour toutes les méthodes ; (b) σ fixe de A et (σ0, gain) de B : grille, même critère (NLL moyenne de validation, évalué en mode verrouillé sur toutes les frames éligibles) ; (c) MLP : 2×32 tanh, Adam lr 1e-3, wd 1e-4, ≤300 époques, arrêt anticipé (patience 25) sur NLL gaussienne de validation ; cinq graines 11, 23, 37, 53, 71.
- Bornes de R : r_min = max(0,25 ; 0,1·médiane(e²)), r_max = max(2·q99(e²), 10·r_min), calculées sur résidus d'entraînement.
- Sous-groupe « dégradé » en simulation : occlusion simulée OU score de détection < 0,6 (seuil fixé a priori ; pas de réglage).
- Décision H2 : mêmes seuils que H1 (≥ 5 % d'erreur, ≥ 2 pp d'écart de couverture, IC bootstrap séquences appariées excluant 0) appliqués à la moyenne par scénario sur graines de simulation ; sur 5 graines : IC fragiles, valeurs individuelles publiées.

## 2026-12-02 — Amendement de grille de réglage (type : pré-test, validation seule)
Premier réglage (grille Q ≤ 300) : optimum de validation à Q=300, bord de la grille (σ_A=4, P0 pos=5, B : σ0=4 gain=1 ; NLL val A=5,712, B=5,692). Un optimum au bord rend la comparaison inéquitable pour les baselines : la grille de Q est étendue à {3…3000}. Aucune graine d'évaluation n'a été lue ; amendement avant sceau. Le réglage est relancé en entier.

## 2026-12-02 — Second amendement de grille (type : pré-test, validation seule)
Avec Q ≤ 3000, l'optimum de validation reste au bord (Q=3000). Cause probable : la NLL poolée pénalise très fortement la surconfiance sur les scénarios à sauts de mouvement et à occlusion longue. Dernière extension, **annoncée comme finale** : Q ∈ {3 … 30000}. Quel que soit le résultat (même au bord), la valeur retenue est conservée et le bord est documenté comme limite ; aucune autre extension. Aucune graine d'évaluation lue.

## 2026-12-02 — Phase 07 terminée ; réglage et scellement du protocole de simulation (type : pré-test)
Réglage de validation (grille finale Q ∈ {3…30000}) : optimum **intérieur** Q=3000 (NLL val, σ=4 : Q=1000 → 5,010 ; 3000 → 4,959 ; 10000 → 5,102). Retenus : Q=3000 px²/s⁴, P0 σ=(5, 5, 30, 30), A : σ=4 px, B : σ0=4 px, gain=1. NLL val du filtre : A=4,947 ; B=4,919. La valeur élevée de Q traduit un modèle de mouvement commun mal ajusté aux scénarios à sauts : limite à discuter. MLP : 5 modèles (graines 11, 23, 37, 53, 71) entraînés sur **GPU** (cuda, RTX 4070), NLL de détection val ≈ 4,019 pour les 5 ; ablations (noimage, noscore, const) avec mêmes données/graines. Hashes des checkpoints dans `configs/protocol/experiments_v1.yaml`. Les checkpoints sont hors Git ; un réentraînement GPU peut différer bit à bit (non-déterminisme CUDA) — la reproductibilité repose sur les hashes et les tolérances.
**Sceau** : le commit contenant `configs/protocol/experiments_v1.yaml` et `configs/tracking/tuned_v1.yaml` précède toute évaluation sur les graines 11–71.

## 2026-12-02 — Évaluation de test de simulation exécutée (type : post-test, protocole scellé)
Run 6c1c41e33bf46acb (commit de scellement 04886c9), une seule exécution. **H2 non soutenue** : gain d'erreur du modèle appris vs meilleure baseline +0,18 % (seuil 5 %), écart de couverture non amélioré (−0,94 pp ; seuil +2 pp), IC face à « confidence » incluant 0. Résultat négatif, aucun réglage après test. Pistes (nouvelle hypothèse, non rétroactive) : Q par régime, modèle de mouvement adapté. Observation exploratoire : l'ablation « const » a le plus petit écart de couverture sur hetero.

## 2026-12-02 — Phase 05 interface Angular (type : prévu)
Application créée et vérifiée (9 tests Vitest, build, essai navigateur avec API réelle, clavier, rechargement par run_id). L'API sert désormais les réglages validés (tuned_v1.yaml) ; deux endpoints ajoutés (liste des runs, vérité terrain artificielle des runs simulés). Aucun résultat scientifique nouveau.

## 2026-12-02 — Phase 06 partielle : split scellé, lecture et appariement KITTI (type : prévu)
Split par identifiants seuls (aucune image ni annotation lue) : fichier `configs/protocol/splits_v1.json`, sha256 e706a3c9…ab036a ; test = 0002, 0014, 0015, 0018, 0019. Code de lecture, audit et appariement testés sur un jeu synthétique. KITTI absent : aucune donnée réelle utilisée, H1 non évaluée. Les commandes de pipeline réel restent à écrire et à valider une fois les données disponibles (voir phase-06.md).

## 2026-12-02 — Phases 10 et 11 (type : prévu)
Article rédigé sur la simulation seule, résultat négatif et H1 non évaluée explicitement signalés ; chiffres vérifiés automatiquement contre les exports. Documentation de réplication écrite ; installation propre non testée.

## 2026-12-02 — Audit KITTI et AMENDEMENT du split (type : pré-résultat, comptages seulement)
Audit des 21 séquences (aucune détection, aucune métrique de méthode lue). Constat : avec `splits_v1` (aveugle aux données), le test avait 76 trajectoires éligibles dont 62 dans 0019 et une séquence (0018) sans piéton, soit 4 unités utilisables (< 5 requises par la règle de décision) ; l'entraînement n'avait que 23 trajectoires (7 séquences sur 12 sans piéton). Décision de l'utilisateur : amender. **splits_v2** (règle fixée avant le tirage, uniquement à partir de comptages) : séquences sans trajectoire éligible écartées (0003, 0005, 0006, 0008, 0018, 0020) ; strates riches (≥ 9 trajectoires : 5 séquences) et légères (10) ; tri sha256("v2:<seed>:<id>") dans chaque strate ; riches 2/1/2 et légères 3/2/5 (test/validation/train). Résultat, accepté sans nouveau tirage : test 0010, 0012, 0014, 0016, 0017 (32 trajectoires) ; validation 0001, 0002, 0015 (15) ; train 0000, 0004, 0007, 0009, 0011, 0013, 0019 (117). Fichier `configs/protocol/splits_v2.json` (sha256 38798f21…09f61) ; `splits_v1.json` conservé comme trace, remplacé. Limite : 32 trajectoires de test, validation de 3 séquences seulement ; IC larges attendus.

## 2026-12-02 — Détection KITTI exécutée (type : prévu, aucune métrique de méthode)
`detect-kitti` : Faster R-CNN R50-FPN COCO_V1 figé (poids sha256 258fb6c6…ac384), seuil 0,3, GPU, 15 séquences du split v2, 5 731 images, 34 591 détections. Caches hashés sous `data/processed/detections/kitti/<seq>/` (hors Git, hashes dans chaque manifeste ; ex. 0019 : f726ab73…c2f). Détecteur identique pour toutes les méthodes ; aucune détection n'a été comparée à la vérité terrain à ce stade.

## 2026-12-02 — Préenregistrement du pipeline KITTI (type : pré-résultat ; écrit avant tout réglage et avant toute lecture du test)
Règles fixées avant d'exécuter `train-kitti` : (1) appariement détection↔GT IoU ≥ 0,5, Hongrie ; détections non appariées = faux positifs exclus de l'entraînement. (2) Dégradé = occlusion KITTI ≥ 2 OU score de détection < 25e percentile des scores de détections appariées de la VALIDATION (arrondi à 3 décimales). (3) Réglage de Q, P0, σ_fixe, (σ0, gain) sur VALIDATION par la même procédure et les mêmes grilles que la simulation (NLL de position, mode verrouillé) ; MLP, ablations et 5 graines (11, 23, 37, 53, 71) entraînés sur TRAIN avec arrêt anticipé sur VALIDATION. (4) H1 primaire = sous-ensemble dégradé, unité = séquence de test, appris = moyenne des 5 graines, seuils de 03 inchangés (5 %, 2 pp, IC bootstrap B=10000 graine 20261202, manques ≤ +2 pp). (5) Insuffisante si < 5 séquences de test avec images dégradées éligibles ou < 30 trajectoires dégradées (trajectoire dégradée = éligible avec ≥ 1 image dégradée). (6) Sous-ensemble « all » = exploratoire. (7) Vitesse GT = différence finie des centres (proxy), vel_rmse exploratoire. (8) Le test n'est lu que par `evaluate-kitti --split test --confirm-sealed`, une fois. Limite connue d'avance : effectif réduit (32 trajectoires de test au total, comptage d'audit), donc « insuffisante » est un résultat plausible.

## 2026-12-02 — Réglage et entraînement KITTI exécutés ; protocole scellé (type : pré-test)
Seuil dégradé (p25 des scores appariés de validation) = 0,974. Réglage validation : Q = 30000 px²/s⁴ (**bord de la grille**, comme en simulation ; valeur conservée conformément au préenregistrement « mêmes grilles », limite documentée : le filtre suit presque la mesure brute), σ_fixe = 6 px, confiance σ0 = 4 px et gain = 1. MLP : 5 graines, 5 513 boîtes d'entraînement, 690 de validation, NLL de détection de validation 3,77–3,89 selon la graine ; ablations noimage, noscore, const entraînées de même. Le commit contenant `configs/protocol/experiments_kitti_v1.yaml` et `configs/tracking/tuned_kitti_v1.yaml` précède toute lecture du split test.

## 2026-12-02 — Évaluation de test KITTI exécutée (type : post-test, protocole scellé au commit d3bfd3a)
Run e7ff2fb0c26c32e2, une seule exécution, split v2 (test : 0010, 0012, 0014, 0016, 0017 ; 32 trajectoires dégradées au sens préenregistré, donc condition d'effectif ≥ 30 remplie de justesse). Sous-ensemble dégradé, moyenne non pondérée par séquence : erreur 7,03 px (R fixe), 7,02 (confiance), 8,34 (appris) ; écart de couverture 95 % 13,5 / 17,9 / 14,0 pp ; manques 3,55 % identiques. **H1 non soutenue** : l'appris est moins bon que les deux baselines (gain −18,8 %), IC appariés de la baisse d'erreur [−4,9 ; +1,0] et [−4,2 ; +0,3] incluant 0 ; amélioration de couverture −0,4 pp. Ensemble « all » (exploratoire) : 9,54 / 8,89 / 11,31 px. H3 diagnostique ok (ΔIDF1 +0,001 vs fixe, +0,008 vs confiance ; ID switches −1,8 et −6,4 en moyenne). Aucun réglage après test. Remarques : une séquence (0010, 2 trajectoires) domine la variance entre graines du modèle appris (écart-type 3,7 px) ; Q est au bord de la grille ; seuil dégradé 0,974 très élevé, donc presque toutes les trajectoires comptent comme dégradées ; la GT KITTI n'est pas une position « vraie » du centre (offsets de boîtes) ce qui gonfle toutes les erreurs.

## 2026-12-02 — Phase 12 : démonstration locale (type : prévu)
Démo locale sur simulation originale uniquement, script de lancement, vérification de bout en bout et audit (médias tiers, secrets) passés ; Docker Compose écrit et validé syntaxiquement mais images non construites (démon arrêté). Aucune exposition externe.
