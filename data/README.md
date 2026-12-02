# Données (hors Git)

- `data/raw/kitti/` : KITTI Tracking (images caméra gauche, labels). **À télécharger manuellement** depuis https://www.cvlibs.net/datasets/kitti/eval_tracking.php (inscription requise, licence CC BY-NC-SA 3.0, usage non commercial). Ne jamais redistribuer.
- `data/raw/demo/` : clip de démonstration local (actuellement 5 images synthétiques sans piéton, juste pour tester la chaîne).
- `data/processed/` : caches de détections, dérivés ; régénérables par `python -m adas_uncertainty.cli detect --config configs/detector/local.yaml`.

## Détecteur figé
Faster R-CNN ResNet-50 FPN, torchvision, poids `fasterrcnn_resnet50_fpn_coco-258fb6c6.pth` (COCO train2017). Seuil de score 0,3 fixé une fois. Poids dans le cache torch de l'utilisateur, jamais dans Git. Voir `LICENSE_NOTE` et `PRETRAIN_NOTE` dans `backend/src/adas_uncertainty/detector/run.py`.
