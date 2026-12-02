# Réplication et lancement local

Windows 11, PowerShell. Python 3.12 (`>=3.12,<3.13`), Node 24, GPU NVIDIA optionnel (l'entraînement bascule sur CPU si CUDA est absent ; un réentraînement GPU n'est pas identique bit à bit : se fier aux hashes et tolérances).

## Installation
```powershell
cd C:\Users\blek\Documents\projects\adas-incertitude-suivi
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -e backend --no-deps
cd frontend; npm ci; cd ..
```
La roue PyTorch CUDA (cu128) est indiquée dans `backend/requirements-lock.txt` ; vérifier la compatibilité avec le pilote local.

## Vérifier
```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m ruff check backend
.\.venv\Scripts\python.exe -m adas_uncertainty.verify_paper
cd frontend; npm test -- --watch=false; npm run build
```

## Lancer l'application
```powershell
.\.venv\Scripts\python.exe -m uvicorn adas_uncertainty.api.main:app --port 8000
cd frontend; npm start      # http://localhost:4200
```
Le bandeau « SIMULATION » est permanent. Les runs sont écrits sous `results/runs/` (non versionné) ; l'identifiant est le début du hash de la configuration.

## Reproduire l'expérience de simulation (ordre)
```powershell
.\.venv\Scripts\python.exe -m adas_uncertainty.cli train                 # réglage sur validation + MLP (GPU si présent)
.\.venv\Scripts\python.exe -m adas_uncertainty.cli train-ablations       # ablations + scellement du protocole
.\.venv\Scripts\python.exe -m adas_uncertainty.cli evaluate --split validation
# Le test est scellé : une seule exécution documentée (run 6c1c41e33bf46acb, commit 04886c9).
.\.venv\Scripts\python.exe -m adas_uncertainty.cli evaluate --split test --confirm-sealed
.\.venv\Scripts\python.exe -m adas_uncertainty.cli analyze --run-id <run_id>
```
Les checkpoints et `results/` ne sont pas versionnés ; les SHA-256 attendus sont dans `configs/protocol/experiments_v1.yaml`. Les exports qui fondent l'article sont dans `paper/tables/` et `paper/figures/`. Relancer le test produit un nouveau run : la valeur de référence reste le run `6c1c41e33bf46acb` du journal.

## Données réelles (KITTI) — étape bloquée par l'accès aux données
1. Créer un compte sur le site KITTI et télécharger le jeu *Tracking* : images couleur caméra gauche (`image_02`) et labels d'entraînement (`label_02`). Licence CC BY-NC-SA 3.0 : usage non commercial, ne pas redistribuer.
2. Décompresser vers `data\raw\kitti\training\image_02\<seq>\*.png` et `data\raw\kitti\training\label_02\<seq>.txt` (séquences 0000 à 0020).
3. `python -m adas_uncertainty.cli prepare-kitti` écrit `data/interim/kitti_audit.json` (effectifs, anomalies).
4. Les étapes suivantes (détection, réglage sur validation, entraînement, évaluation unique sur les séquences de test de `configs/protocol/splits_v1.json`) ne sont pas encore implémentées en ligne de commande : voir `docs/preuve-phases/phase-06.md`. Le split est déjà scellé.
