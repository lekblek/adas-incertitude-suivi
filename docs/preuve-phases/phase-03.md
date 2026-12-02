# Preuve phase 03 — détecteur figé, cache, lecture d'images/vidéo

Statut : **partiellement terminée** : chaîne technique validée (adaptateur, indices causaux, cache hashé, CLI, lecture dossier/vidéo) ; **non fait** : clip de piétons réels avec overlay (aucune vidéo propre/licenciée disponible ; KITTI requis, voir phase 06). Les images de démonstration sont synthétiques et ne contiennent pas de piéton : 0 détection, ce qui est cohérent mais ne valide pas la qualité de détection.

Fichiers : `detector/{adapter,features,cache,manifest,run}.py`, `configs/detector/local.yaml`, `data/README.md`, `backend/tests/test_detector_cache.py`, dépendance `opencv-python-headless` 5.1.0.

Choix (pré-test) : Faster R-CNN ResNet-50 FPN COCO_V1 (torchvision), classe personne, seuil 0,3 gelé. Source des poids : https://download.pytorch.org/models/fasterrcnn_resnet50_fpn_coco-258fb6c6.pth, SHA-256 mesuré : `258fb6c638b15964ddcdd1ae0748c5eef1be9e732750120cc857feed3faac384`. Téléchargement (~160 Mo) effectué dans le cache torch utilisateur. Indices : score, w/h/u/v relatifs, netteté (variance du Laplacien), luminosité, calculés sur l'image courante seulement.

## Commandes et sorties
```
python -m pytest backend/tests -q   -> 26 passed
python -m ruff check backend        -> All checks passed!
python -m adas_uncertainty.cli detect --config configs/detector/local.yaml   (x2, GPU)
  -> 5 frames, 0 détections, sha256=8d615631c2cc0f849d78c6029fa428d47a03f2cc7b451ca348767414c229f90b (identique aux deux exécutions)
```
Tests : hash identique à deux chargements, observations manquantes = liste vide, cache altéré rejeté, indices dans [0,1], erreurs explicites (crop hors image, score NaN).

## Limites
Domaine : COCO vs KITTI (proximité non quantifiée). Non-déterminisme GPU possible : le cache fait foi (construit une fois). Pas encore d'overlay vidéo réel.
