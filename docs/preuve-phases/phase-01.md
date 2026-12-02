# Preuve phase 01 — simulateur et vérité terrain

Statut : **terminée**.

Fichiers : `backend/src/adas_uncertainty/{common.py,cli.py,sim/{models,generator,scenarios,viz}.py}`, `configs/simulation/*.yaml` (9 scénarios du protocole 10 + `smoke`), `backend/tests/test_simulation.py`.

Choix : qualité latente q_t pilote le bruit réel (caché) et les indices observables (score, netteté, luminosité) ; GT, occlusions, oracle d'association et paramètres cachés sont dans des fichiers séparés de `scene.json` (public). Cette corrélation est une **hypothèse du simulateur** ; un gain sur simulation ne dit rien sur images réelles.

## Commandes et sorties réelles
```
python -m pytest backend/tests -q        -> 8 passed
python -m ruff check backend             -> All checks passed!
python -m adas_uncertainty.cli simulate --config configs/simulation/smoke.yaml --out results/smoke
  scene.json  37f7a5ab3b2dc7e24c8368e5b5a2804f421c27db8d66f015d8ac782972d319cd
  ground_truth.json ec3dc81984db67b053afd40319cf072e452a61f0cf22c7bd038c137eb55a98f5
  hidden.json 69711908b9f33ffe86edd50ccc47a65cf6e4aad42159be2d69640b8c2df4cf35
(deuxième exécution, même graine : hashes identiques)
--seed 43 : scene.json 5e9e821e4cf88a042462a3b10f627b5e6f3f5905d5bdacc14fd9fe9c2eb31118 (différent)
python -m adas_uncertainty.cli plot-scene --scene results/smoke --out results/smoke/scene.png
```
Tests : même graine → mêmes octets ; autre graine → différent ; nombre exact de frames masquées par une occlusion ; pas de fuite GT dans `scene.json` ; cas jouet sans bruit (centre détecté = GT, vitesse constante) ; aller-retour écriture/lecture ; faux positifs marqués dans l'oracle.

## Limites
Scénarios artificiels (peut favoriser un modèle appris). Pas de rendu d'image synthétique (centres uniquement). `results/` n'est pas versionné.
