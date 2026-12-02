# Reproductibilité

- `sensitivity_q.py` : sensibilité à Q **sur la validation seulement** (KITTI et simulation hétéroscédastique) -> `../tables/sensitivity_q.csv`.
- `diagnostics.py` : tests de permutation exacts (inversion de signes) et biais des résidus d'entraînement -> `../tables/diagnostics.json`. Post hoc, exploratoire.
- Pipelines et protocoles d'origine : `docs/replication.md`, `configs/protocol/`, runs scellés `6c1c41e33bf46acb` (simulation) et `e7ff2fb0c26c32e2` (KITTI).
- Les points de contrôle GPU ne sont pas reproductibles bit à bit ; les empreintes fournies (`../supplementary-materials/checkpoints/SHA256SUMS.txt`) identifient les modèles évalués.
- KITTI n'est pas redistribué (CC BY-NC-SA 3.0) : à télécharger séparément.
