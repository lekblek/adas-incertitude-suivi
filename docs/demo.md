# Démonstration locale (phase 12)

**Prototype de recherche, pas un ADAS** : aucune validation de sûreté, de latence ni d'usage véhicule (voir `docs/12-limites-et-securite.md`). La démo n'utilise que des **scènes simulées originales** (aucune image ni annotation KITTI) ; le bandeau « SIMULATION — vérité terrain artificielle » reste visible. Elle reste **locale** : aucun déploiement public n'a été réalisé.

## Lancement sans Docker (chemin vérifié)
```powershell
.\deploy\demo.ps1
```
Ouvre deux fenêtres : API (`http://127.0.0.1:8000/docs`) et interface (`http://127.0.0.1:4200`). Créer un run simulé (R fixe, confiance, appris), parcourir les frames au clavier, exporter le zip. Le modèle « appris » exige les checkpoints locaux (`results/models/r_v1/`, générés par `train`, non versionnés).

## Vérification automatique
Avec l'API lancée :
```powershell
.\.venv\Scripts\python.exe deploy\demo_check.py
```
Contrôle santé, création/exécution d'un run, export (manifeste, config, pistes, avertissements, métriques ; aucune image), refus d'un run trop grand (422) et d'un identifiant de scène arbitraire (404), et audit des fichiers suivis par Git (aucun média, poids, archive ni motif de secret).

## Limites de ressources (déjà codées dans l'API)
Runs simulés : ≤ 600 images, ≤ 8 piétons ; un seul run actif (429 sinon) ; identifiants validés par expression régulière ; sorties confinées sous `results/` ; aucun envoi de fichier ni chemin arbitraire.

## Docker Compose (optionnel ; construit et vérifié le 2 décembre 2026)
`deploy/compose.yaml`, `Dockerfile.backend` (CPU), `Dockerfile.frontend` (nginx), ports liés à `127.0.0.1`, racine en lecture seule, mémoire et CPU plafonnés, `results/` monté en volume (aucun poids ni donnée dans l'image). `docker compose -f deploy/compose.yaml config` valide la syntaxe ; les images `deploy-api` et `deploy-ui` ont été construites (≈ 3,5 min) et démarrées ; `deploy/demo_check.py` passe contre l'API conteneurisée (santé, run, export, limites, audit) et l'UI répond sur `127.0.0.1:4200` avec proxy vers l'API. Non vérifié : lancement sur machine vierge. Pour relancer : `docker compose -f deploy/compose.yaml up --build`. Le modèle appris n'est disponible dans l'image que si `results/models/r_v1/` existe sur l'hôte.

## Exposition externe
Non réalisée et non recommandée sans contrôle d'accès, audit de licences et limites supplémentaires (étape 12 de la feuille de route). KITTI (CC BY-NC-SA 3.0) ne doit jamais être servi.
