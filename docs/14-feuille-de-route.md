# Feuille de route pédagogique — du dépôt vide à l'article

**Convention** : E = essentiel pour l'étude/article ; O = optionnel. Les chemins sont des **cibles à créer**, pas du code déjà présent. Les commandes des phases ultérieures ne deviennent exécutables qu'après création des modules indiqués. Exécuter depuis la racine, sous PowerShell (`PS`) ou Git Bash (`Bash`) sur Windows ; `python` désigne le Python de `.venv`. Si une commande dépend d'une version CLI, vérifier 17 et consigner la version. Chaque phase se termine par une entrée dans `docs/journal-recherche.md` et un fichier `docs/preuve-phases/phase-XX.md` contenant commit, commandes, sorties utiles, limites et preuve du critère de sortie. `FAILED` signifie rester dans la phase. Différencier `terminée` et `partiellement implémentée`.

## 00 — Dépôt, environnement et scellement du plan [E, difficulté 2/5]

- **Objectif / prérequis** : partir de cette archive ou d'un dépôt vide ; lire 00, 03, 09, 10, 16 et 17 avant choix des versions et du détecteur.
- **Fichiers** : `backend/pyproject.toml`, `backend/src/adas_uncertainty/__init__.py`, `backend/tests/`, `frontend/` plus tard, `.gitignore`, `configs/protocol/splits_v1.json` (après métadonnées en 06), `docs/journal-recherche.md`, `docs/preuve-phases/phase-00.md`. Ne pas créer de faux manifeste de split à ce stade.
- **Étapes** : initialiser Git, vérifier `py --version`, `node --version`, `npm --version`, Docker optionnel, mémoire/disque/GPU ; choisir Python et Node supportés par PyTorch/Angular, consigner choix ; créer venv et squelette Python typé, lint/test ; geler fichier de dépendances compatible et enregistrer le commit de la version initiale du protocole 10. Les versions restent « à vérifier » tant que l'installation n'est pas faite.
- **Commandes** : PS `git init; py --version; node --version; npm --version; py -m venv .venv; .\.venv\Scripts\python.exe -m pip --version`; Bash `git init; python --version; node --version; npm --version; python -m venv .venv; .venv/Scripts/python.exe -m pip --version`. Après création du paquet : PS `.\.venv\Scripts\python.exe -m pip install -e './backend[dev]'`; Bash `.venv/Scripts/python.exe -m pip install -e './backend[dev]'`.
- **Tests / sortie / livrables** : commande `python -m pytest backend/tests -q` avec test d'import réel et `python -m ruff check backend`; preuve versions, hash Git du protocole, environnement et lock validés. Risque : compatibilité Windows/PyTorch, espaces disque. Docker n'est pas requis.

## 01 — Simulateur et vérité terrain [E, difficulté 3/5]

- **Prérequis** : 00. **Fichiers** : `backend/src/adas_uncertainty/sim/{models,generator,scenarios}.py`, `configs/simulation/*.yaml`, `backend/tests/test_simulation.py`, CLI `__main__.py` et `docs/preuve-phases/phase-01.md`.
- **Étapes** : définir repères 04 ; générer trajectoires à vitesse constante et changements bornés, identités, observations avec bruit gaussien constant/variable, masques de détection, faux positifs et occlusions ; séparer GT des entrées filtre ; sérialiser config/graine/hashes et un jeu jouet traçable à la main.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli simulate --config configs/simulation/smoke.yaml --out results/smoke`; `python -m pytest backend/tests/test_simulation.py -q` (après définition de CLI et config).
- **Tests / sortie / livrables** : mêmes hashes avec seed identique, variation attendue avec seed différente, nombre exact de frames masquées ; visualisation simple des points ; preuve manifestes. Risque : scénarios artificiels trop favorables ; ne pas en déduire résultat réel.

## 02 — Kalman fixe, règle heuristique et visualisation locale [E, difficulté 3/5]

- **Prérequis** : 01, modèle 04–05. **Fichiers** : `tracking/{kalman,fixed,confidence,association}.py`, `evaluation/basic.py`, `backend/tests/test_kalman.py`, `configs/tracking/*.yaml`, `docs/preuve-phases/phase-02.md`.
- **Étapes** : prédiction avec `dt`, Joseph, Cholesky, mesures manquantes, même `Q/P0` ; comparaison fixe et règle de confiance ; traces `x,P,R,mode` et première figure simulation générée en Python ; si multiobjet, association commune versionnée.
- **Commandes** : PS/Bash `python -m pytest backend/tests/test_kalman.py -q`; `python -m adas_uncertainty.cli run --config configs/simulation/smoke.yaml` après ajout du sous-programme `run`.
- **Tests / sortie / livrables** : solution numérique sur cas de référence et croissance de `P` en 5 frames sans mesure ; même hash d'observations ; figure avec unités. Risque : instabilité et inversion de matrice ; traiter comme échec explicite.

## 03 — Détecteur figé et vidéo [E, difficulté 4/5]

- **Prérequis** : 02 ; vidéo propre de test ou deux séquences d'entraînement KITTI autorisées. **Fichiers** : `detector/{adapter,cache,manifest}.py`, `data/README.md`, `configs/detector/*.yaml`, `backend/tests/test_detector_cache.py`, preuve 03.
- **Étapes** : retenir un modèle avec poids et licence vérifiables, vérifier données de pré-entraînement ; extraire boîtes piéton/scores et horodatages ; conserver images brutes localement ; générer cache immuable et hash, puis adapter la lecture vidéo ; ne pas utiliser le détecteur pour entraîner `R` sur test.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli detect --config configs/detector/local.yaml`; `python -m pytest backend/tests/test_detector_cache.py -q` (CLI à créer ici).
- **Tests / sortie / livrables** : détections identiques et hash identique à deux chargements ; clip propre avec overlay et manques visibles ; notice de licence/poids/domaine. Risque : installation GPU, vidéo sans consentement ou contamination de train ; privilégier CPU et vidéo créée/licenciée.

## 04 — API FastAPI de runs locaux [E, difficulté 3/5]

- **Prérequis** : 02–03. **Fichiers** : `api/{main,schemas,routes,runner}.py`, `backend/tests/test_api.py`, `openapi.json` exporté, preuve 04.
- **Étapes** : implémenter contrats 07, validation de config, exécution non bloquante dans un processus local unique, états/erreurs, pagination, restrictions de chemins et exports sans média protégé ; isoler moteur Python pur de HTTP.
- **Commandes** : PS/Bash `python -m pytest backend/tests/test_api.py -q`; `python -m uvicorn adas_uncertainty.api.main:app --reload`; PS `Invoke-RestMethod http://127.0.0.1:8000/api/v1/health`; Bash `curl http://127.0.0.1:8000/api/v1/health`.
- **Tests / sortie / livrables** : réponse `/health`, OpenAPI téléchargeable, 202/422/404/409 démontrés et run reproduit via CLI. Risque : tâches longues en requête HTTP et accès arbitraire au système ; tests de refus requis.

## 05 — Angular, simulation et comparaison [E, difficulté 4/5]

- **Prérequis** : 04 et UX 08. **Fichiers** : `frontend/package.json`, `frontend/package-lock.json`, `frontend/src/app/{core,scenes,player,experiments,results}`, tests UI, preuve 05.
- **Étapes** : vérifier version Node supportée, `npx @angular/cli new frontend` **uniquement si dossier frontend inexistant** ; types depuis OpenAPI, mode simulation, paramètres, lecteur frame, trois overlays, ellipses, graphiques et états ; respecter clavier et séparation réel/simulé. Pas de simulation calculée dans Angular.
- **Commandes** : PS `cd frontend; npm ci; npm start`; Bash `cd frontend && npm ci && npm start`. Vérification : PS/Bash `npm test -- --watch=false` puis `npm run build` dans `frontend/`.
- **Tests / sortie / livrables** : même `run_id` après rechargement, graphe avec unités, lecteurs synchronisés, erreur API visible et essai clavier documenté. Risque : performance des gros JSON ; pagination/échantillonnage côté affichage sans changer données d'évaluation.

## 06 — KITTI, sous-ensemble local et split scellé [E, difficulté 4/5]

- **Prérequis** : 03 et 09 ; accès légal au dataset, espace disque. **Fichiers** : `data/{kitti,schemas}.py`, `configs/protocol/splits_v1.json`, `configs/protocol/dataset_manifest.json`, `backend/tests/test_kitti.py`, preuve 06.
- **Étapes** : lire seulement les identifiants/métadonnées nécessaires pour fixer le split 12/4/5, sauvegarder manifeste/hash avant inspection des résultats ; préparer deux séquences de train pour smoke ; importer boîtes/occlusion/DontCare/timestamps et auditer classes, effectifs, horodatages, doublons ; préparer cache détecteur pour toutes séquences autorisées sans changer de modèle entre méthodes. Ne jamais committer images ni GT.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli prepare-kitti --config configs/protocol/kitti.yaml`; `python -m pytest backend/tests/test_kitti.py -q` (commandes implémentées dans cette phase).
- **Tests / sortie / livrables** : split disjoint, hash scellé, 2 séquences de train chargeables, audit d'effectifs et exclusions, références de licence. Risque : cinq séquences test trop pauvres ; appliquer 03 sans choisir de nouvel échantillon sur résultats.

## 07 — Apprentissage de `R_t` [E, difficulté 5/5]

- **Prérequis** : 05–06, train/validation fixés, méthode 05. **Fichiers** : `learning/{features,dataset,network,train,infer}.py`, `configs/training/*.yaml`, `backend/tests/test_covariance.py`, preuve 07.
- **Étapes** : apparier détections et GT train, journaliser exclusions ; calculer indices uniquement causaux ; normalisation train ; entraîner MLP aux résidus par NLL, cinq graines, early stopping validation ; conserver poids, métriques validation et `R` bornée ; ne pas ouvrir test.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli train --config configs/training/r_v1.yaml`; `python -m pytest backend/tests/test_covariance.py -q`.
- **Tests / sortie / livrables** : SPD sur extrêmes, `R` de taille 2×2 en px², entraînement sous-ensemble sur CPU, courbes train/val et checkpoints signés ; détection sans score = erreur contrôlée. Risque : peu de résidus dégradés, surajustement ; signaler modèle inutilisable plutôt que forcer une conclusion.

## 08 — Comparaison, association et ablations [E, difficulté 5/5]

- **Prérequis** : 07 et protocole scellé 10. **Fichiers** : `evaluation/{matching,tracking,metrics,ablations}.py`, `configs/protocol/experiments_v1.yaml`, tests métriques, preuves 08.
- **Étapes** : produire cache de détections unique, appariement oracle isolé, suivi libre sans GT ; trois filtres et ablations, simulations cinq graines puis validation ; exécuter test **une seule fois après gel**, conserver toute répétition justifiée.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli evaluate --config configs/protocol/experiments_v1.yaml --split validation`; après gel `python -m adas_uncertainty.cli evaluate --config configs/protocol/experiments_v1.yaml --split test`; `python -m pytest backend/tests/test_metrics.py -q`.
- **Tests / sortie / livrables** : hash détecteur identique pour tous, compteurs de prédictions manquantes et dénominateurs, HOTA via TrackEval si intégré ; export brut complet. Risque : fuite GT via association oracle ; afficher clairement mode oracle et ne pas calculer HOTA opérationnel dans ce mode.

## 09 — Analyse statistique et figures [E, difficulté 4/5]

- **Prérequis** : 08, aucun réglage après test. **Fichiers** : `evaluation/{statistics,figures}.py`, `paper/{figures,tables}`, `results/runs/<id>/analysis.json`, tests bootstrap, preuve 09.
- **Étapes** : agréger trajectoire → séquence → graines ; IC bootstrap séquences appariées 10 000 tirages, comparer aux deux baselines, vérifier effet et manques, analyse leave-one-out, sous-groupes et dix échecs ; générer figures et tableaux avec unités, N, provenance.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli analyze --run-id <RUN_ID> --protocol configs/protocol/experiments_v1.yaml`; `python -m pytest backend/tests/test_statistics.py -q`.
- **Tests / sortie / livrables** : exemple artificiel avec IC attendu et exclusion zéro correctement traitée, décision H1 `soutenue|non soutenue|insuffisante` avec justificatifs, figures régénérées. Risque : petit nombre de séquences ; publier scores individuels et limites, aucune surinterprétation.

## 10 — Rédaction de l'article [E, difficulté 3/5]

- **Prérequis** : 09 et bibliographie 17. **Fichiers** : `paper/article.md` (éventuellement `.tex` ensuite), `paper/figures/*`, `paper/tables/*`, preuve 10.
- **Étapes** : remplir résumé et sections du plan 13 avec chiffres issus des exports, distinguer comparaison oracle/en ligne, résultats simulés/réels, limitations, références et licences ; rédiger même en cas de résultat défavorable ; faire relire indépendamment claims, unités et interprétation.
- **Commandes** : PS/Bash `python -m adas_uncertainty.cli verify-paper --paper paper/article.md --run-id <RUN_ID>` après création de ce contrôle ; `git diff --check`.
- **Tests / sortie / livrables** : table claim → fichier de résultats, figures horodatées et reproductibles, aucun chiffre sans source ; article complet révisable. Risque : confondre nuance statistique et causalité en conduite ; revue 12.

## 11 — Relecture, relecture par un tiers et réplication [E, difficulté 4/5]

- **Prérequis** : 10. **Fichiers** : `docs/replication.md`, `docs/preuve-phases/phase-11.md`, `paper/verification.md`, corrections ciblées.
- **Étapes** : repartir d'une installation propre ; installer depuis lock, régénérer scène simulée, run réel autorisé et figures, vérifier chaque hash et chaque phrase chiffrée, relecture méthodologique et licences ; noter déviation matériel/temps. Si test réel impossible sur seconde machine, documenter les commandes, hashes et obstacle, sans déclarer réplication achevée.
- **Commandes** : PS/Bash `python -m pytest backend/tests -q`; `python -m ruff check backend`; `(cd frontend && npm ci && npm run build)` pour Bash ; PS `cd frontend; npm ci; npm run build; cd ..`; puis `python -m adas_uncertainty.cli reproduce --run-id <RUN_ID>` si sous-commande créée.
- **Tests / sortie / livrables** : journal de réplication, différences numériques bornées, article corrigé et ensemble des sorties citées vérifiables ; acceptation par revue, pas par affirmation. Risque : indisponibilité des données tiers ; préciser procédure d'accès et limite de réplication.

## 12 — Démonstration limitée [O, difficulté 3/5]

- **Prérequis** : 11 pour exposition publique, revue 12/09 des licences ; résultat positif non requis. **Fichiers** : `deploy/`, `Dockerfile` backend et frontend si utile, `docs/demo.md`, preuve 12.
- **Étapes** : privilégier simulation originale ou vidéo autorisée ; figer une démo locale reproductible, avertissement « prototype de recherche », limiter uploads/taille/temps, vérifier contrôles d'accès si exposition externe. Docker Compose optionnel pour lancer API/UI localement ; aucun poids/donnée KITTI dans image publique.
- **Commandes** : PS/Bash `docker compose -f deploy/compose.yaml config`; `docker compose -f deploy/compose.yaml up --build` si Docker choisi ; `python -m pytest backend/tests -q`.
- **Tests / sortie / livrables** : lancement sur machine propre, scénario simulé et export, audit d'absence de média tiers et de secret ; capture d'écran autorisée, URL seulement si déploiement effectivement réalisé. Risque : coûts et exposition involontaire ; rester local en cas de doute.

## Extensions après l'article initial [O]

Cyclistes avec effectifs et annotation 2D documentés ; nuScenes caméra seule avec projection et nouveau protocole 2 Hz ; ensuite état 3D en mètres, calibration et horodatage des capteurs, association temporelle et radar. Chaque extension exige **nouvelle hypothèse, nouvelle GT, nouvelles métriques et nouvel audit de licences**, sans modifier rétroactivement H1. Ne pas retarder phases 09–11 pour ces extensions.
