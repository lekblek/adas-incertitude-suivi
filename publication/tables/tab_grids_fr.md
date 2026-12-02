| Élément | Valeur |
|:--------------------------------------------------|:--------------------------------------------------|
| Grille Q (px²/s⁴) | 3, 10, 30, 100, 300, 1 000, 3 000, 10 000, 30 000 |
| Grille σ (R fixe) | 2, 3, 4, 6, 8 |
| Grille P₀ (position ; vitesse) | {5, 10, 20} × {15, 30, 60} |
| Grille (σ₀ ; g) | {1,5 ; 2 ; 3 ; 4} × {0 ; 1 ; 2 ; 4} |
| Critère de réglage | NLL de position, validation, association verrouillée |
| MLP | 7 entrées → 32 → 32 → 2, tanh, sortie sigmoïde bornée |
| Optimiseur | Adam, pas 10⁻³, décroissance de poids 10⁻⁴, ≤ 300 époques, patience 25 |
| Graines d'initialisation | 11, 23, 37, 53, 71 |
| Graines simulation (train / val / test / E1) | 1001–1012 / 2001–2004 / 11, 23, 37, 53, 71 / 3001–3060 |
| Simulateur (hetero) | 150 images, 3 piétons, 10 Hz, σ₀ = 2 px, g = 4, qualité AR(1) φ = 0,9, moyenne 0,7, 1242 × 375 px |
| Porte de Mahalanobis (association en ligne) | χ² 2 ddl, 99 % |
| Bootstrap | B = 10 000, graine 20261202, unité = scène/séquence |
| Équivalence (E2) | TOST, α = 0,05, marges ±5 % (erreur), ±2 pp (couverture) |
