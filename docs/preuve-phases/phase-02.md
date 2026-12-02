# Preuve phase 02 — Kalman fixe/confiance, évaluation de base, figure

Statut : **terminée pour les comparateurs A (fixe) et B (confiance)** ; le comparateur C (appris) vient en phase 07 via la même interface `RProvider`. L'association en ligne (IoU + gating de Mahalanobis + Hongrie) est implémentée ; son évaluation (MOT) vient en phase 08.

Fichiers : `tracking/{kalman,providers,engine}.py`, `evaluation/basic.py`, `experiments.py`, `configs/tracking/smoke.yaml`, `backend/tests/test_kalman.py`.

Décisions : Cholesky (jamais d'inverse) pour K ; Joseph ; erreurs explicites `TrackingError` (dt invalide, NaN, R non SPD, P non SPD) ; mesure absente = prédiction seule ; même moteur pour toutes les méthodes (seul `R` change) ; `track_id` = indice GT en mode locked (oracle).

## Commandes et sorties réelles
```
python -m pytest backend/tests -q   -> 22 passed
python -m ruff check backend        -> All checks passed!
python -m adas_uncertainty.cli run --config configs/tracking/smoke.yaml
  -> results/runs/951c8dd00f40a450 (config_hash 951c8dd0…, observations identiques pour les 2 méthodes)
```
Tests : cas de référence calculé à la main (P prédite = [[2,25;1,5],[1,5;2]], gain, mise à jour), Joseph avec R≈1e-12 reste SPD, P croît sur 5 prédictions sans mesure, dt variable/invalide, NaN/R nulle → erreur, hash des observations inchangé, déterminisme, prédiction seule pendant occlusion, pertes de piste comptées en `miss`, dénominateurs cohérents, refus du mode locked sans oracle.

Sortie du run de fumée (réglages NON optimisés, 60 frames, 2 piétons, résultat de développement sans valeur scientifique) : erreur de centre moyenne ≈ 2,0 px pour les deux méthodes ; couverture 95 % = 1,0 (sur-conservateur, `Q`/`P0` non réglés). Figure : `results/runs/951c8dd00f40a450/trajectoire.png` (ellipses 95 % « incertitude du modèle », pointillé = pas de mise à jour).

## Limites
Q, P0, σ non réglés (réglage = validation, phases 07-08). Sur-couverture attendue à ce stade. Le mode locked utilise la GT : diagnostic seulement.
