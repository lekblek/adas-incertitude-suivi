"""Insère dans les deux sources Markdown la section 6.4 (extensions E1-E3), les annexes B/C et les mises à jour associées.

Exécuté une seule fois (idempotent : ne fait rien si la section 6.4 existe déjà).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "manuscript/src"
E3C = sys.argv[1] if len(sys.argv) > 1 else "E3COMMIT"


def rep(s: str, a: str, b: str) -> str:
    assert a in s, a[:70]
    return s.replace(a, b, 1)


EN_64 = """## 6.4 Pre-specified extensions (E1–E3, run after the internal review)

To address limits raised by the internal review, three extensions were specified in `docs/protocole-extensions.md` and committed *before* execution (commits `22927e0` and `E3COMMIT`). They do not replace the sealed decisions on H1 and H2.

**E1 — more simulation seeds.** With the sealed models and settings, 60 new seeds (3001–3060, disjoint from training, validation and test) of the heteroscedastic scenario ({{e1_frames}} eligible frames per method) give mean errors of {{e1_err3_fixed}}, {{e1_err3_confidence}} and {{e1_err3_learned}} px (fixed, confidence, learned). The paired differences (baseline − learned; positive means the learned model is better) are {{e1_diff_fixed}} px against fixed R (bootstrap 95 % CI {{e1_ci_fixed}}) and {{e1_diff_confidence}} px against confidence R (CI {{e1_ci_confidence}}). The gain over the best baseline is {{e1_gain}} % and the coverage-gap change {{e1_gapimpr}} pp: **H2 is not supported with {{e1_n}} units either**. On the degraded subset (exploratory) the learned model is better than fixed R by {{e1d_diff_fixed}} px (CI {{e1d_ci_fixed}}) and close to the confidence rule ({{e1d_diff_confidence}} px, CI {{e1d_ci_confidence}}); degraded coverage gaps are {{e1d_gap_fixed}} / {{e1d_gap_confidence}} / {{e1d_gap_learned}} pp.

**E2 — equivalence tests (TOST).** The margin was set to ±5 % of the compared baseline's mean error (±2 pp for the coverage gap), α = 0.05 (Table 5). With 60 seeds, the learned model is *equivalent* within ±5 % to both baselines on the all-frames error (90 % CI against fixed R {{e1_tost_ci_fixed}} px, margin {{e1_tost_m_fixed}} px; against confidence R {{e1_tost_ci_confidence}} px, margin {{e1_tost_m_confidence}} px). The data thus rule out a gain of 5 % or more: this is a positive statement of a small effect, not merely an absence of significance. On the degraded subset the learned model is better than fixed R beyond the margin and equivalent to the confidence rule. With five units (sealed simulation and KITTI) most verdicts are inconclusive, as expected from the low power.

{{tab_tost}}

: Table 5. Equivalence tests (TOST, α = 0.05) on paired error differences (baseline − learned, px); equivalence if the 90 % CI lies within ± margin (± 5 % of the baseline's mean error). Results with n = 5 are mostly inconclusive.

**E3 — bias correction before the test.** The mean training residual (detection − ground truth), ({{e3_bu}} ; {{e3_bv}}) px over {{e3_nres}} matches, was estimated on the training set only and subtracted from every detected box for all methods; tuning and the MLP were redone on the corrected training and validation data (Q = {{e3_q}}, fixed σ = {{e3_sigma_fixed}} px, (σ₀ ; g) = {{e3_conf}}, degraded threshold {{e3_thr}}). The KITTI test set had already been read once, so this is an exploratory second pass. On the degraded subset ({{e3_ndeg}} trajectories) the errors are {{e3d_err_fixed}} / {{e3d_err_confidence}} / {{e3d_err_learned}} px, and {{e3_err_fixed}} / {{e3_err_confidence}} / {{e3_err_learned}} px on all frames. The learned model remains behind the best baseline (gain {{e3d_gain}} %, coverage-gap change {{e3d_gapimpr}} pp), and all comparisons are inconclusive (Table 5; bootstrap CI against fixed R {{e3d_ci_fixed}} px). Without sequence 0010 the differences learned − fixed and learned − confidence are {{e3_loo_fixed}} and {{e3_loo_conf}} px. The correction did not reduce the unit-mean errors of the baselines compared with the uncorrected run ({{k_err_fixed}} / {{k_err_confidence}} px for fixed and confidence on the degraded subset), so the bias does not by itself explain the KITTI result; with five sequences, the question remains open.

# 7. Analysis of the results"""

FR_64 = """## 6.4 Extensions pré-spécifiées (E1–E3, exécutées après la revue interne)

Pour répondre aux limites soulevées par la revue interne, trois extensions ont été spécifiées dans `docs/protocole-extensions.md` et commitées *avant* exécution (commits `22927e0` et `E3COMMIT`). Elles ne remplacent pas les décisions scellées sur H1 et H2.

**E1 — plus de graines en simulation.** Avec les modèles et réglages scellés, 60 graines nouvelles (3001–3060, disjointes de l'entraînement, de la validation et du test) du scénario hétéroscédastique ({{e1_frames}} images éligibles par méthode) donnent des erreurs moyennes de {{e1_err3_fixed}}, {{e1_err3_confidence}} et {{e1_err3_learned}} px (fixe, confiance, appris). Les différences appariées (baseline − appris ; positif : l'appris est meilleur) valent {{e1_diff_fixed}} px face à R fixe (IC bootstrap à 95 % {{e1_ci_fixed}}) et {{e1_diff_confidence}} px face à R confiance (IC {{e1_ci_confidence}}). Le gain face à la meilleure baseline est de {{e1_gain}} % et la variation de l'écart de couverture de {{e1_gapimpr}} pp : **H2 n'est pas soutenue avec {{e1_n}} unités non plus**. Sur le sous-ensemble dégradé (exploratoire), l'appris est meilleur que R fixe de {{e1d_diff_fixed}} px (IC {{e1d_ci_fixed}}) et proche de la règle « confiance » ({{e1d_diff_confidence}} px, IC {{e1d_ci_confidence}}) ; les écarts de couverture dégradés sont de {{e1d_gap_fixed}} / {{e1d_gap_confidence}} / {{e1d_gap_learned}} pp.

**E2 — tests d'équivalence (TOST).** La marge a été fixée à ±5 % de l'erreur moyenne de la baseline comparée (±2 pp pour l'écart de couverture), α = 0,05 (Tableau 5). Avec 60 graines, l'appris est *équivalent* à ±5 % aux deux baselines sur l'erreur toutes images (IC à 90 % face à R fixe {{e1_tost_ci_fixed}} px, marge {{e1_tost_m_fixed}} px ; face à R confiance {{e1_tost_ci_confidence}} px, marge {{e1_tost_m_confidence}} px). Les données excluent donc un gain de 5 % ou plus : c'est l'affirmation positive d'un petit effet, non une simple absence de significativité. Sur le sous-ensemble dégradé, l'appris est meilleur que R fixe au-delà de la marge et équivalent à la règle « confiance ». Avec cinq unités (simulation scellée et KITTI), la plupart des verdicts sont non concluants, comme attendu vu la faible puissance.

{{tab_tost}}

: Tableau 5. Tests d'équivalence (TOST, α = 0,05) sur les différences appariées d'erreur (baseline − appris, px) ; équivalence si l'IC à 90 % est inclus dans ± marge (± 5 % de l'erreur moyenne de la baseline). Les résultats à n = 5 sont pour la plupart non concluants.

**E3 — correction du biais avant le test.** Le résidu moyen d'entraînement (détection − vérité terrain), ({{e3_bu}} ; {{e3_bv}}) px sur {{e3_nres}} appariements, a été estimé sur l'entraînement seul puis retranché à chaque boîte détectée pour toutes les méthodes ; réglages et MLP ont été refaits sur l'entraînement et la validation corrigés (Q = {{e3_q}}, σ fixe = {{e3_sigma_fixed}} px, (σ₀ ; g) = {{e3_conf}}, seuil de dégradation {{e3_thr}}). Le test KITTI ayant déjà été lu une fois, il s'agit d'une seconde passe exploratoire. Sur le sous-ensemble dégradé ({{e3_ndeg}} trajectoires), les erreurs sont de {{e3d_err_fixed}} / {{e3d_err_confidence}} / {{e3d_err_learned}} px, et de {{e3_err_fixed}} / {{e3_err_confidence}} / {{e3_err_learned}} px sur toutes les images. L'appris reste derrière la meilleure baseline (gain {{e3d_gain}} %, variation de l'écart de couverture {{e3d_gapimpr}} pp), et toutes les comparaisons sont non concluantes (Tableau 5 ; IC bootstrap face à R fixe {{e3d_ci_fixed}} px). Sans la séquence 0010, les différences appris − fixe et appris − confiance valent {{e3_loo_fixed}} et {{e3_loo_conf}} px. La correction n'a pas réduit les erreurs moyennes par séquence des baselines par rapport à l'exécution non corrigée ({{k_err_fixed}} / {{k_err_confidence}} px pour fixe et confiance sur le sous-ensemble dégradé) : le biais n'explique donc pas à lui seul le résultat KITTI ; avec cinq séquences, la question reste ouverte.

# 7. Analyse des résultats"""

ALGO = """```text
Algorithm 1 — Kalman step with measurement covariance R_t (px, px/s)
input : state (x, P) at t-1 ; dt ; detection z_t (or none) ; R provider
x- <- F(dt) x ;  P- <- F P F^T + Q(dt, q)                     # constant-velocity prediction
if no detection : (x, P) <- (x-, P-) ; return                  # prediction only, flagged
R_t <- provider(features of z_t)                               # fixed | confidence | learned MLP
S <- H P- H^T + R_t ; check S symmetric positive definite      # no silent repair
K <- solve(S, H P-)^T via Cholesky                             # no explicit inverse
x <- x- + K (z_t - H x-)
P <- (I - K H) P- (I - K H)^T + K R_t K^T                      # Joseph form, symmetrise, SPD check

Algorithm 2 — Protocol (one domain)
1  split data into train / validation / test (test sealed)
2  tune Q, P0, sigma (fixed R), (sigma0, g) (confidence R) on validation by position NLL, locked association
3  train MLP on train residuals (NLL averaged per sequence), early stopping on validation, 5 seeds
4  write thresholds and hashes (config, checkpoints, split, detections); commit            <- seal
5  evaluate the 3 methods on test with identical detections, Q, P0; locked association (oracle, diagnostic)
6  per unit (scene/sequence): mean error, coverage 50/80/95 %, NLL, miss rate; learned = mean over 5 seeds
7  decision: gain >= 5 % vs best baseline, gap improvement >= 2 pp, paired bootstrap CIs exclude 0, miss <= +2 pp
8  labelled extras: exact permutation, TOST equivalence, leave-one-sequence-out
```
"""

ANNEX_EN = """
# Appendix B. Hyperparameters and settings {-}

{{tab_hyper}}

: Table B1. Retained tracker settings (selected on validation by position NLL; test data not used).

{{tab_grids}}

: Table B2. Search grids, training settings, seeds and statistical settings. The Q grid reached its upper edge (30,000) on KITTI; in simulation it had been extended twice before sealing.

# Appendix C. Pseudocode {-}

""" + ALGO

ANNEX_FR = """
# Annexe B. Hyperparamètres et réglages {-}

{{tab_hyper}}

: Tableau B1. Réglages retenus du suivi (choisis sur la validation par NLL de position ; test non utilisé).

{{tab_grids}}

: Tableau B2. Grilles de recherche, entraînement, graines et réglages statistiques. La grille de Q atteint son bord supérieur (30 000) sur KITTI ; en simulation elle avait été étendue deux fois avant le scellement.

# Annexe C. Pseudo-code {-}

""" + ALGO


def build(lang: str) -> None:
    f = SRC / ("paper-en.md" if lang == "en" else "article-fr.md")
    s = f.read_text(encoding="utf-8")
    if "## 6.4" in s:
        print(lang, "déjà appliqué")
        return
    head7 = "# 7. Analysis of the results" if lang == "en" else "# 7. Analyse des résultats"
    s = rep(s, head7, (EN_64 if lang == "en" else FR_64).replace("E3COMMIT", E3C))
    if lang == "en":
        s = rep(s, "Neither H2 nor H1 is supported.", "Neither H2 nor H1 is supported. Extensions run afterwards confirm this: with 60 further simulation seeds the learned model is equivalent within ±5 % to both baselines (TOST), and bias-corrected KITTI remains inconclusive with five sequences.")
        s = rep(s, "Five units per domain (the simulation could use more seeds; five were fixed in the protocol);", "Five units per domain in the sealed protocol (E1 used 60 simulation seeds, but KITTI stays at five sequences);")
        s = rep(s, "(c) With five units power is low: absence of significance does not prove absence of effect.", "(c) With five units power is low: absence of significance does not prove absence of effect; with 60 simulation seeds (E1, E2) equivalence within ±5 % is established, but not on KITTI.")
        s = rep(s, "box-convention bias;", "box-convention bias (a pre-test correction, E3, did not change the verdict, with five sequences);")
        s = rep(s, "Checkpoints (≈ 10 kB) and fingerprints:", "Extension protocol (`docs/protocole-extensions.md`, commit `22927e0`) and raw exports `publication/tables/e1_*`, `e3_*`. Checkpoints (≈ 10 kB) and fingerprints:")
        s = s.rstrip("\n") + "\n" + ANNEX_EN
    else:
        s = rep(s, "H2 et H1 ne sont pas soutenues.", "H2 et H1 ne sont pas soutenues. Des extensions exécutées ensuite le confirment : avec 60 graines de simulation supplémentaires, l'appris est équivalent à ±5 % aux deux baselines (TOST), et KITTI à biais corrigé reste non concluant avec cinq séquences.")
        s = rep(s, "Cinq unités par domaine (la simulation pourrait en comporter davantage ; cinq ont été fixées au protocole) ;", "Cinq unités par domaine dans le protocole scellé (E1 a utilisé 60 graines de simulation, mais KITTI reste à cinq séquences) ;")
        s = rep(s, "(c) Avec cinq unités, la puissance est faible : l'absence de significativité ne prouve pas l'absence d'effet.", "(c) Avec cinq unités, la puissance est faible : l'absence de significativité ne prouve pas l'absence d'effet ; avec 60 graines de simulation (E1, E2), l'équivalence à ±5 % est établie, mais pas sur KITTI.")
        s = rep(s, "biais de convention des boîtes ;", "biais de convention des boîtes (une correction avant test, E3, n'a pas changé le verdict, avec cinq séquences) ;")
        s = rep(s, "Points de contrôle (≈ 10 ko)", "Protocole des extensions (`docs/protocole-extensions.md`, commit `22927e0`) et exports bruts `publication/tables/e1_*`, `e3_*`. Points de contrôle (≈ 10 ko)")
        s = s.rstrip("\n") + "\n" + ANNEX_FR
    f.write_text(s, encoding="utf-8")
    print(lang, "ok")


if __name__ == "__main__":
    if not subprocess:
        raise SystemExit
    build("en")
    build("fr")
