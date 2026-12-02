# Preuve phase 06 — KITTI : lecture, split scellé, appariement

Statut : **partielle**. Tout le code qui ne nécessite pas les données est écrit et testé sur un jeu synthétique. **KITTI n'est pas présent sur la machine** (`data/raw/kitti/` absent) : aucun audit réel, aucune détection réelle, aucun entraînement réel, aucune métrique réelle n'ont été produits. H1 (données réelles) reste donc **non évaluée**.

## Réalisé
- `data/kitti.py` : lecture des labels (`label_02/<seq>.txt`, 17 champs, erreurs explicites), séquences `0000–0020`, audit des effectifs (trajectoires, éligibles ≥ 25 px et ≥ 5 images, occlusion, DontCare, doublons, boîtes hors image).
- Split **scellé avant toute lecture de donnée** : règle `sha256("20261202:<id>")` croissant → 5 test, 4 validation, 12 train, sous-ensemble de dev 2 séquences. Fichier `configs/protocol/splits_v1.json`, sha256 `e706a3c968a770269b87353cbce4b30a433991703a26e969b5f9417275ab036a`. Test : 0002, 0014, 0015, 0018, 0019 ; validation : 0007, 0011, 0013, 0016.
- `evaluation/matching.py` : appariement détections ↔ GT par IoU ≥ 0,5 (seuil a priori) + Hongrie ; les détections sans GT sont des faux positifs exclus de l'entraînement (comptés) ; `RealOutput` compatible `evaluate_locked`. Occlusion « dégradée » = niveau KITTI ≥ 2. La vitesse GT est une différence finie du centre (proxy bruité, exploratoire).
- `learning/dataset.py::from_real` : résidus détection − GT pour l'entraînement (train/validation uniquement).
- Commande `prepare-kitti` : audit + manifeste, sort avec le code 2 et une procédure si KITTI est absent (vérifié).

## Vérifications réelles
```
python -m pytest backend/tests -q   -> 56 passed (dont 5 tests KITTI sur jeu synthétique)
python -m ruff check backend        -> propre
python -m adas_uncertainty.cli prepare-kitti -> "KITTI absent ..." exit=2
```

## Reste à faire une fois KITTI présent (procédure exacte)
1. Télécharger depuis le site KITTI (compte requis, licence non commerciale) les images `image_02` et les labels `label_02` du jeu Tracking ; placer sous `data/raw/kitti/training/image_02/<seq>/*.png` et `data/raw/kitti/training/label_02/<seq>.txt`.
2. `python -m adas_uncertainty.cli prepare-kitti` (audit, effectifs ; vérifier ≥ 5 séquences de test et ≥ 30 trajectoires dégradées sinon verdict « insuffisante »).
3. Détecter avec le détecteur figé (`detect`), puis fixer sur la **validation** le seuil de score « dégradé », le réglage Q/R et entraîner le MLP sur le train ; sceller dans le journal ; évaluer le test une seule fois.
Les commandes `detect-kitti`, `train-kitti`, `evaluate-kitti` ne sont **pas** encore écrites : elles réutilisent `pipeline_sim` et `matching` mais n'ont pas été testées sur de vraies données ; les écrire sans données risquerait un protocole non vérifié.

## Limites
Aucune donnée réelle lue. Le seuil IoU de 0,5 et la règle d'occlusion sont des choix a priori, modifiables sur la validation seulement.
