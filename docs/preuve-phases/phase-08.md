# Preuve phase 08 — comparaisons et ablations (simulation)

Statut : **terminée sur simulation ; réel non fait** (KITTI). Protocole scellé par le commit `04886c9` (fichiers `configs/protocol/experiments_v1.yaml` et `configs/tracking/tuned_v1.yaml`) **avant** toute lecture des graines d'évaluation 11–71. L'évaluation de test de simulation a été exécutée **une seule fois**.

Fichiers : `evaluation/{protocol_eval,tracking,basic}.py`, `backend/tests/test_metrics.py`. Garde-fous codés : vérification des hashes des checkpoints et de la config réglée, refus si `configs/` n'est pas commité, `--confirm-sealed` obligatoire pour `test`.

Mêmes scènes (même hash d'observations par scène, enregistré au manifeste) pour toutes les méthodes : fixed, confidence, learned (×5 graines), ablations noimage / noscore / const (×5). Association : `locked` (oracle, diagnostic) et `online` (IoU + Mahalanobis + Hongrie, sans GT à l'exécution). HOTA/TrackEval n'est pas intégré : écart consigné, seuls IDF1, ID switches et fragmentation sont rapportés.

## Commandes et sorties
```
python -m adas_uncertainty.cli evaluate --split validation               -> results/runs/b15444745bce755e (contrôle de chaîne, 4 graines)
python -m adas_uncertainty.cli evaluate --split test --confirm-sealed    -> results/runs/6c1c41e33bf46acb (2970 lignes ; git_clean_configs = True)
```
Manifeste : git_sha `04886c9158a376fdb80a9d24634ab98fdde19e69` ; SHA-256 du protocole `72cb90cf…b78d` ; de la config réglée `2a69ce26…94c7c`. Export brut : `paper/tables/sim_test_raw_6c1c41e33bf46acb.csv` (SHA-256 `d1225d95…0ddf`).

## Limites
Un seul run de test de simulation, 5 graines par scénario. Pas de données réelles. Le mode `locked` n'est pas une performance opérationnelle.
