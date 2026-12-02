# Preuve phase 07 — apprentissage de R_t (simulation)

Statut : **terminée sur simulation** ; **non réalisée sur KITTI** (phase 06 bloquée, accès au jeu requis). Le réseau est appliqué à des indices simulés (score, w, h, u, v, netteté, luminosité) reliés par construction à la variance cachée : résultat non transposable aux images réelles.

Fichiers : `learning/{features,dataset,network,train,infer}.py`, `pipeline_sim.py`, `backend/tests/test_covariance.py`.

Méthode : MLP 2×32 tanh → 2 variances diagonales bornées `r_min + (r_max-r_min)·sigmoid(a)` ; bornes depuis les résidus d'entraînement (`max(0,25 ; 0,1·médiane)` et `max(2·q99 ; 10·r_min)`) ; perte NLL gaussienne moyennée par séquence ; Adam lr 1e-3, wd 1e-4 ; arrêt anticipé (patience 25) sur validation ; 5 graines (11, 23, 37, 53, 71). Données : graines de simulation d'entraînement 1001–1012 et de validation 2001–2004, 9 scénarios. **Entraînement sur GPU** (cuda, RTX 4070) : champ `device` = `cuda` dans les métadonnées des checkpoints ; checkpoints sauvegardés sur CPU.

Réglage des baselines (validation seule ; deux amendements de grille consignés au journal) : Q = 3000, P0 σ = (5, 5, 30, 30), A σ = 4 px, B σ0 = 4 px gain 1. NLL de validation du filtre : A 4,947 ; B 4,919. NLL de détection de validation du MLP ≈ 4,019 (5 graines : 4,0185 à 4,0207).

## Commandes et sorties
```
python -m pytest backend/tests -q   -> 50 passed
python -m ruff check backend        -> All checks passed!
python -m adas_uncertainty.cli train             (réglage CPU + 5 modèles GPU)
python -m adas_uncertainty.cli train-ablations   (noimage, noscore, const x 5 graines) + écriture du protocole
```
Checkpoints SHA-256 (r_v1) : seed11 `dfb535bf…0713`, seed23 `f7df741b…ffaa31`, seed37 `195dae91…a5cc`, seed53 `6d1d6784…19e85`, seed71 `c8616fb1…123295a` ; liste complète dans `configs/protocol/experiments_v1.yaml`.

Tests : R SPD et bornée pour entrées extrêmes (S résoluble), gradients finis, rejet NaN/hors plage, corrélation netteté↔variance apprise < −0,3, aucun appel au réseau sans détection.

## Limites
Checkpoints hors Git ; un réentraînement CUDA peut différer bit à bit. Aucune image réelle impliquée. Gain limité attendu quand Q est grand (voir phase 08).
