# Preuve phase 09 — statistiques et figures (simulation)

Statut : **terminée sur simulation** ; l'analyse réelle (H1) n'est pas faite.

Fichiers : `evaluation/{statistics,analysis}.py`, `backend/tests/test_statistics.py` (8 tests : IC attendu sur exemples artificiels, exclusion de zéro, cas d'égalité, manques > 2 pp, moins de 5 unités = insuffisante). Bootstrap : B = 10 000, graine 20261202, IC percentile 95 %, unités = scènes appariées (jamais les frames).

Commande : `python -m adas_uncertainty.cli analyze --run-id 6c1c41e33bf46acb` → `analysis.json` (copie : `paper/tables/sim_test_analysis_6c1c41e33bf46acb.json`), figures `paper/figures/{erreur_par_scenario,ecart_couverture,fiabilite}.png`, tables `paper/tables/test_*.csv`.

## Résultats observés (simulation, split test de simulation, 5 graines)
| Décision | n | Gain d'erreur vs meilleure baseline | Amélioration de l'écart de couverture (pp) | Verdict |
| --- | --- | --- | --- | --- |
| H2 primaire (hetero, toutes frames) | 5 | +0,18 % | −0,94 | **non soutenue** |
| hetero, dégradé (exploratoire) | 5 | +2,0 % | −0,36 | non soutenue |
| tous scénarios (exploratoire) | 45 | −0,01 % | +0,05 | non soutenue |

Hetero : erreur moyenne fixed 3,25 px, confidence 3,09 px, learned 3,08 px. Face à « fixed », l'erreur du modèle appris est plus basse de 0,16 px (IC 95 % [0,14 ; 0,18]) mais l'écart de couverture n'est pas meilleur ; face à « confidence », IC [−0,013 ; 0,019] px (inclut 0). Dispersion entre graines d'initialisation (hetero) : écart-type 0,013 px. H3 (diagnostique) : IDF1 non dégradé de plus de 2 points et ID switches non aggravés face aux deux baselines (ΔIDF1 +0,085 vs fixed, +0,016 vs confidence).

Ablations (hetero) : learned 3,083 px / écart 3,59 pp ; noimage 3,103 / 3,12 ; noscore 3,086 / 3,44 ; const 3,171 / 1,27.

## Limites
5 graines par scénario : IC fragiles (valeurs individuelles dans `analysis.json`). Q = 3000 rend le filtre proche de la mesure brute et peut masquer l'effet de R ; non modifié après le test. Les sous-analyses (dégradé, ablations, tous scénarios) sont exploratoires.
