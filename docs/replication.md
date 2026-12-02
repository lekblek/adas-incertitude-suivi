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

## Données réelles (KITTI Tracking)
1. Télécharger (compte KITTI, licence CC BY-NC-SA 3.0, non redistribuable) `data_tracking_image_2.zip` et `data_tracking_label_2.zip`, extraire les dossiers `training/` vers `dataaw\kitti\` (`training\image_02\<seq>\*.png`, `training\label_02\<seq>.txt`).
2. Pipeline (ordre ; le test est scellé, une seule exécution documentée : run e7ff2fb0c26c32e2) :
```powershell
.\.venv\Scripts\python.exe -m adas_uncertainty.cli prepare-kitti        # audit + splits_v2 si absent
.\.venv\Scripts\python.exe -m adas_uncertainty.cli detect-kitti         # détecteur figé, caches hashés
.\.venv\Scripts\python.exe -m adas_uncertainty.cli train-kitti          # réglage validation, MLP train, protocole scellé (à commiter)
.\.venv\Scripts\python.exe -m adas_uncertainty.cli evaluate-kitti --split test --confirm-sealed
.\.venv\Scripts\python.exe -m adas_uncertainty.cli analyze-kitti --run-id <run_id>
```
Les hashes attendus sont dans `configs/protocol/experiments_kitti_v1.yaml`. Un réentraînement GPU ne redonne pas les mêmes poids bit à bit : relancer `train-kitti` change les hashes et invalide le scellement.
