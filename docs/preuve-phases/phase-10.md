# Preuve phase 10 — article

Statut : **terminée** ; l'article (`paper/article.md`) rapporte deux résultats **négatifs** : H2 en simulation (run 6c1c41e33bf46acb) et H1 sur KITTI (run e7ff2fb0c26c32e2).

Chaque nombre du résultat principal provient d'exports identifiables du run `6c1c41e33bf46acb` (`paper/tables/*`, SHA-256 du CSV brut `d1225d95…0ddf`). Vérification automatique : `python -m adas_uncertainty.verify_paper` → contrôles OK (simulation et KITTI), 0 échec (aussi dans `backend/tests/test_verify_paper.py`). Elle contrôle les erreurs, écarts de couverture, effectifs, verdict, gains, ΔIDF1, dispersion des graines et le hash.

Limites de la vérification : elle ne contrôle pas les phrases qualitatives ni les IC cités dans le texte (relus à la main contre `sim_test_analysis_*.json`) ; les références bibliographiques sont celles de `docs/17-bibliographie.md`, non revérifiées en ligne dans cette session. Aucune revendication ADAS.
