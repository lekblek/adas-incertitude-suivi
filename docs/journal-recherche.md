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
