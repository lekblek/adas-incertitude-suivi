# Preuve phase 04 — API FastAPI de runs locaux

Statut : **terminée** pour les 9 endpoints de `docs/07` (origin simulée). Les scènes KITTI et le split test (verrouillé : 403) seront branchés en phase 06/08. La méthode `learned` répond 409 tant qu'aucun checkpoint n'existe.

Fichiers : `api/{schemas,service,main}.py`, `backend/tests/test_api.py`, `backend/openapi.json` (9 chemins), `experiments.py` (moteur pur partagé CLI/API ; format des runs : `metrics.json[scene][method][subset]`, `tracks.jsonl` avec clé `association` = locked|online).

Décisions : run_id = 16 premiers hex du hash de la configuration canonique (idempotent) ; un seul run actif (429) dans un thread ; états `queued/running/succeeded/failed` persistés (`status.json`, écriture atomique) ; identifiants validés par regex (aucun chemin client) ; observations publiques uniquement (aucune GT sérialisée) ; ellipse 95 % calculée côté serveur depuis `P` ; CORS limité à localhost:4200. `requires-python` resserré à `>=3.12,<3.13` (syntaxe générique PEP 695 utilisée).

## Commandes et sorties réelles
```
python -m pytest backend/tests -q   -> 33 passed
python -m ruff check backend        -> All checks passed!
python -m uvicorn adas_uncertainty.api.main:app --port 8000   (démarrage réel)
  GET  /api/v1/health          -> {"status":"ok","version":"0.1.0"}
  POST /api/v1/experiments     -> 202 {"run_id":"2f733788cf412f87","status":"queued"} puis succeeded
  GET  /experiments/ffff…      -> 404 ; POST {} -> 422
```
Tests : health/OpenAPI, pagination, split test 403, absence de GT dans les observations, 202 + idempotence + métriques avec dénominateurs + pistes + export zip, 422 (schéma, champ inconnu), 404 (run/scène inconnus, traversée de chemin), 409 (run incomplet, learned sans checkpoint), 429 (run actif).

## Limites
Pas d'upload, pas d'auth (usage local). La reproduction CLI d'un run API exige la même configuration canonique (non démontrée ici). Pas de pagination par curseur opaque stable (offset simple).
