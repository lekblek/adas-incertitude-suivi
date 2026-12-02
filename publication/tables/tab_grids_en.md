| Item | Value |
|:--------------------------------------------------|:--------------------------------------------------|
| Q grid (px²/s⁴) | 3, 10, 30, 100, 300, 1,000, 3,000, 10,000, 30,000 |
| σ grid (fixed R) | 2, 3, 4, 6, 8 |
| P₀ grid (position; velocity) | {5, 10, 20} × {15, 30, 60} |
| (σ₀; g) grid | {1.5, 2, 3, 4} × {0, 1, 2, 4} |
| Tuning criterion | Position NLL on validation, locked association |
| MLP | 7 inputs → 32 → 32 → 2, tanh, bounded sigmoid output |
| Optimiser | Adam, lr 10⁻³, weight decay 10⁻⁴, ≤ 300 epochs, patience 25 |
| Initialisation seeds | 11, 23, 37, 53, 71 |
| Simulation seeds (train / val / test / E1) | 1001–1012 / 2001–2004 / 11, 23, 37, 53, 71 / 3001–3060 |
| Simulator (hetero) | 150 frames, 3 pedestrians, 10 Hz, σ₀ = 2 px, g = 4, AR(1) quality φ = 0.9, mean 0.7, 1242 × 375 px |
| Mahalanobis gate (online association) | χ², 2 d.o.f., 99 % |
| Bootstrap | B = 10,000, seed 20261202, unit = scene/sequence |
| Equivalence (E2) | TOST, α = 0.05, margins ±5 % (error), ±2 pp (coverage) |
