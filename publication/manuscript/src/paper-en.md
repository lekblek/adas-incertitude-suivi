---
title: "Learned Measurement Covariance in a Kalman Filter for 2D Pedestrian Tracking: A Controlled, Pre-Registered Evaluation with Negative Results in Simulation and on KITTI"
author: "Blek Gedeon, independent researcher"
date: "2 December 2026 — working draft, not submitted"
lang: en-GB
---

**Keywords**: Kalman filter; measurement covariance; aleatoric uncertainty; pedestrian tracking; calibration; pre-registered evaluation; negative result.

# Abstract

**Background.** In Kalman-filter pedestrian tracking, the measurement covariance R is usually a global tuning constant. Letting R depend on per-detection quality is an old idea, yet its practical value for 2D image-plane tracking has, to our knowledge, not been settled by a controlled, pre-registered evaluation. **Objective.** We test whether a small MLP (two hidden layers of 32 units) that predicts two measurement variances from causal detection cues (score, relative box size and position, sharpness, brightness) improves position error and calibration over a fixed R and a score-based R. **Methods.** Three constant-velocity Kalman filters share detections, motion model, Q and P₀; only R differs. Evaluation uses oracle-locked association on simulated scenes (hypothesis H2) and on five held-out KITTI Tracking sequences (hypothesis H1). Protocols, thresholds and tuning were frozen (dated journal, Git commit, file hashes) before any test data were read; the primary test metrics were read once per domain, and the additional analyses on test data are labelled exploratory. **Results.** In heteroscedastic simulation the mean error is {{s_err3_fixed}}, {{s_err3_confidence}} and {{s_err3_learned}} px for fixed, confidence and learned R; the learned model's gain over the best baseline is {{h2_gain}} % against a 5 % threshold. On KITTI (degraded subset, {{h1_n_deg_traj}} trajectories) the errors are {{k_err_fixed}}, {{k_err_confidence}} and {{k_err_learned}} px: the learned model is nominally worse ({{h1_gain}} %, intervals including 0). Neither H2 nor H1 is supported. Extensions run afterwards confirm this: with 60 further simulation seeds the learned model is equivalent within ±5 % to both baselines (TOST), and bias-corrected KITTI remains inconclusive with five sequences. **Conclusions.** Under this protocol, predicting R from detection cues brings no pre-registered benefit, for the very large process noise selected on validation; on KITTI the negative sign rests on a single two-track sequence (§6.3). Small samples (five units per domain), a large process noise Q (validation optimum at the grid edge on KITTI) and a box-convention bias in KITTI annotations limit the scope of this finding. Nothing here concerns in-vehicle use.

# Résumé

**Contexte.** Dans un suivi de piétons par filtre de Kalman, la covariance de mesure R est généralement un réglage global ; la faire dépendre de la qualité de chaque détection est une idée ancienne dont l'intérêt en suivi image 2D n'était pas établi par une évaluation contrôlée et pré-enregistrée. **Méthode.** Trois filtres de Kalman à vitesse constante partagent détections, modèle de mouvement, Q et P₀ ; seul R diffère (fixe, fonction du score, ou prédit par un MLP). Évaluation en association verrouillée sur simulation (H2) et sur cinq séquences de test KITTI (H1), protocole scellé avant lecture du test. **Résultats.** En simulation, gain de l'appris sur la meilleure baseline : {{h2_gain}} % (seuil 5 %) ; sur KITTI, l'appris est moins bon ({{h1_gain}} %). H2 et H1 ne sont pas soutenues. **Conclusion.** Aucun bénéfice préenregistré ; la portée est limitée par l'effectif, par Q et par un biais de convention des boîtes.

# 1. Introduction

Tracking-by-detection, in the line of SORT [@bewley2016] and Deep SORT [@wojke2017], relies on a Kalman filter [@kalman1960] whose measurement covariance R encodes how much each detection is trusted. In practice R is often a constant, although detection quality varies strongly with occlusion, apparent size, blur and lighting [@dollar2012]. A detection-dependent covariance helps only if it reflects the true error; if miscalibrated it is harmful, because the Kalman gain amplifies overconfidence. The question is delicate on real data, where the "true" centre of a pedestrian depends on annotation conventions.

We ask a deliberately narrow question: *in 2D pixel-space tracking, does predicting R with a small network improve, against thresholds fixed before testing, position error and calibration relative to two reasonable references?* All outputs are box centres in pixels; nothing is converted to metres or physical speeds.

**Contributions.** (i) A test bed in which a single factor varies (R), with detections, Q, P₀ and motion model strictly shared, a numerically controlled covariance, and explicit handling of frames without detection. (ii) A pre-registered protocol sealed by fingerprints (commit, hashes of checkpoints, split and detection caches), applied to two domains: simulation and KITTI. (iii) Two negative results, reported with sample sizes, denominators and uncertainty, and accompanied by analyses explicitly labelled exploratory. We claim no novelty of principle: predicting measurement covariances from cues has precedents (Section 2).

# 2. Scientific background and related work

**Adaptive noise estimation.** Identifying the noise covariances of a Kalman filter is a classical problem [@mehra1970]. Recent approaches learn parts of the filter: KalmanNet replaces the gain computation by a recurrent network for partially known dynamics [@revach2022], an extension estimates the associated uncertainty [@klein2022], and the Backprop KF makes the filter differentiable to learn its components end to end, including observation-noise covariances predicted from raw images in visual tracking [@haarnoja2016] — a direct precedent of the principle tested here. A related study addresses uncertainty quantification for adaptive measurement noise in Kalman-filter-based object tracking [@ulreich2024].

**Tracking-by-detection.** SORT [@bewley2016] associates by IoU with Hungarian assignment [@kuhn1955]; Deep SORT adds an appearance descriptor [@wojke2017]; ByteTrack exploits low-score detections [@zhang2022]; OC-SORT mitigates filter drift during occlusion [@cao2023]; 3D baselines use a simple Kalman filter [@weng2020] and probabilistic formulations of 3D tracking have been proposed [@chiu2021].

**Learned aleatoric uncertainty and calibration.** Estimating an input-dependent variance by maximising the Gaussian likelihood goes back to mean–variance networks [@nix1994] and serves as an aleatoric-uncertainty model in vision [@kendall2017]. The negative log-likelihood is a proper scoring rule [@gneiting2007]; calibration of deep networks is studied in [@guo2017].

**Positioning.** These works make the idea plausible. They do not answer the question tested here: a pre-registered gain, on frozen detections from a common detector, with controlled association, in 2D pixels, against a simple score-based rule. Our evaluation targets this gap, not novelty of principle.

# 3. Research problem, question and hypotheses

**Problem.** To measure, without ambiguity from association or detections, the added value of a learned measurement covariance.

**Research question.** In a 2D constant-velocity Kalman filter, does a measurement covariance predicted by a network from causal detection cues reduce the centre error and the gap to the nominal 95 % coverage relative to (A) a fixed R and (B) a score-based R?

**Hypotheses** (thresholds fixed a priori; they are protocol choices, not established results).

- **H1 (primary, real data).** On the degraded subset of held-out KITTI sequences, the mean per-sequence error of (C) is at least 5 % below that of the best baseline, the 95 % coverage gap is reduced by at least 2 percentage points (pp), both paired 95 % bootstrap CIs exclude 0 against both baselines, and the rate of frames without prediction exceeds no baseline by more than 2 pp. Fewer than 5 test sequences or fewer than 30 degraded trajectories: "insufficient".
- **H2 (secondary, simulation).** Same criteria on the heteroscedastic scenario, with 5 independent seeds.
- **H3 (diagnostic).** In full tracking, IDF1 does not degrade by more than 2 points and identity switches do not increase.

# 4. Theoretical foundations

**Model.** State $x_t=[u,v,\dot u,\dot v]^\top$ (pixels, pixels/s), observation $z_t=[u,v]^\top$:

$$x_{t}=F\,x_{t-1}+w_t,\qquad z_t=H\,x_t+\varepsilon_t,\qquad w_t\sim\mathcal N(0,Q),\ \varepsilon_t\sim\mathcal N(0,R_t).$$

$F$ is the constant-velocity transition; $Q$ follows the piecewise-constant acceleration model, per axis, with acceleration variance $q$ (px²/s⁴):

$$Q_{\text{axis}}=q\begin{pmatrix}\Delta t^4/4&\Delta t^3/2\\ \Delta t^3/2&\Delta t^2\end{pmatrix},\qquad \Delta t=0.1\ \text{s}.$$

**Update.** With $S_t=HP_{t|t-1}H^\top+R_t$ and gain $K_t=P_{t|t-1}H^\top S_t^{-1}$ computed by a Cholesky solve (never an explicit inverse), the covariance is updated in Joseph form, symmetrised and checked for positive definiteness:

$$P_{t|t}=(I-K_tH)\,P_{t|t-1}\,(I-K_tH)^\top+K_tR_tK_t^\top.$$

When no detection is available, only the prediction step runs. Any anomaly (invalid time step, non-finite value, non-positive-definite matrix) raises an explicit error.

**Proper score and calibration.** For a position error $e_t$ and predicted position covariance $P^{\text{pos}}_t$, the bivariate negative log-likelihood and squared Mahalanobis distance are

$$\mathrm{NLL}_t=\tfrac12\big(\log\det P^{\text{pos}}_t+e_t^\top (P^{\text{pos}}_t)^{-1}e_t+2\log 2\pi\big),\qquad d_t^2=e_t^\top (P^{\text{pos}}_t)^{-1}e_t .$$

A frame is "covered" at the 95 % level if $d_t^2\le\chi^2_{2,0.95}\approx 5.991$. The **coverage gap** is $|\hat c_{95}-0.95|$ in pp; it penalises over- and under-coverage symmetrically.

# 5. Materials and methods

## 5.1 Model architecture and comparators

Figure 1 summarises the test bed. The three comparators differ **only** in $R_t$:

- **(A) Fixed R**: $R=\sigma^2 I$.
- **(B) Confidence R**: $R_t=\big(\sigma_0(1+g(1-s_t))\big)^2 I$, with $s_t$ the detection score.
- **(C) Learned R**: an MLP with two 32-unit $\tanh$ hidden layers outputs $a_t\in\mathbb R^2$; $r_{j}=r_{\min,j}+(r_{\max,j}-r_{\min,j})\,\sigma(a_{t,j})$ and $R_t=\mathrm{diag}(r)$. The bounds, computed from training residuals only, are $r_{\min}=\max(0.25,\,0.1\,\mathrm{med}(e^2))$ and $r_{\max}=\max(2\,q_{99}(e^2),\,10\,r_{\min})$; they guarantee a symmetric positive-definite $R_t$ with no repair step. Inputs are the score, relative box width and height, relative centre position, sharpness (Laplacian variance) and brightness, normalised with frozen training statistics. The loss is the Gaussian negative log-likelihood $\tfrac12(\log\det R+e^\top R^{-1}e)$ of detection-minus-truth residuals, averaged per sequence and then across sequences; Adam [@kingma2015] (learning rate $10^{-3}$, weight decay $10^{-4}$, at most 300 epochs, early stopping with patience 25 on validation), five initialisations (seeds 11, 23, 37, 53, 71), trained on GPU with PyTorch [@paszke2019].

![](../../figures/png/fig_architecture_en.png){width=100%}

*Figure 1. Architecture of the test bed. The three filters receive the same detections and share F, H, Q and P₀.*

## 5.2 Detections, association and tracking

On KITTI the detector is a Faster R-CNN [@ren2017] ResNet-50 [@he2016] FPN [@lin2017] pre-trained on COCO [@lin2014] (frozen torchvision weights, SHA-256 `258fb6c6…ac384`), "person" class, score threshold 0.3, cached with fingerprints; all three methods read the same cache. **Locked association** (diagnostic, never presented as operational) assigns each detection to the ground-truth identity by IoU ≥ 0.5 and Hungarian assignment [@kuhn1955]; it isolates estimation from association effects. An **online tracker** without ground truth (IoU and Mahalanobis gating, Hungarian assignment, death after 5 consecutive predictions) supports the H3 diagnostic.

## 5.3 Experimental protocol

*Pre-registration and sealing.* Thresholds, metrics, decision rules, seeds and tuning grids were recorded in a dated journal before execution. The protocol (configurations, fingerprints of checkpoints, split and caches) was committed to Git before the test set was read; the evaluation tool refuses to run if fingerprints or the `configs/` tree differ. Fingerprints and commits are given in Section 14.

*Tuning.* On validation only: Q, P₀, σ (A) and (σ₀, g) (B) by grid search on the position NLL under locked association; Q and P₀ are then frozen for all methods. In simulation, the optimum of Q lay at the grid edge in two successive tunings; the grid was extended twice before sealing (up to 30,000), after which the optimum is interior (Q = 3,000). On KITTI the optimum is at the grid edge (Q = 30,000); the value was kept as pre-registered (same grids). This limitation is discussed in Sections 8 and 10.

*Eligibility.* A trajectory is evaluated if its ground-truth box is at least 25 px tall over at least 5 consecutive frames and it has at least one matched detection; only eligible frames count.

## 5.4 Datasets

**Simulation.** An original generator (no third-party media): a latent quality state $q_t$ (AR(1), mean 0.7) drives hidden noise, $\sigma_t=\sigma_0(1+\text{gain}\,(1-q_t))$, and the observable cues (score, sharpness, brightness). Nine scenarios: low noise, high noise, heteroscedastic (primary: 150 frames, 3 pedestrians, $\sigma_0=2$ px, gain 4), 10 % and 30 % detection dropout, short and long occlusions, motion jumps, and false positives with crossing. Seeds: training 1001–1012, validation 2001–2004, test 11, 23, 37, 53, 71. By construction the cues *can* inform the noise: this bench favours methods (B) and (C) and serves as a plausibility check.

**KITTI Tracking** [@geiger2012]. The 21 annotated training sequences of the left camera (licence CC BY-NC-SA 3.0, no data redistributed), pedestrian class, 10 Hz assumed. The initial split, computed from identifiers only, proved unusable at the sample-size audit (four usable test sequences, 23 training trajectories). It was **amended before any method metric was computed**, from counts only: sequences with no eligible pedestrian are discarded, the rest are stratified into "rich" (≥ 9 trajectories) and "light" and assigned by fingerprint ranking. The result (Table 1) was accepted without redrawing. These are training sequences of the benchmark; scores are not official KITTI scores.

{{tab_split}}

: Table 1. Amended KITTI split (`splits_v2`, SHA-256 `38798f21…09f61`). Eligible trajectories = box height ≥ 25 px over ≥ 5 consecutive frames.

## 5.5 Metrics and statistical analysis

Aggregation frames → trajectory → sequence (unweighted means). Metrics: mean centre error (px), 50/80/95 % coverage, coverage gap (pp), bivariate NLL, rate of frames without prediction with denominators. Subsets: *degraded* (KITTI occlusion ≥ 2 or score below a validation-fixed threshold; in simulation, simulated occlusion or score < 0.6) and *normal*. The unit of analysis is the sequence (KITTI) or the scene (simulation); the learned model's score is the mean over its five initialisations. Uncertainty is a paired percentile bootstrap (B = 10,000, seed 20261202) of the mean of per-unit differences [@efron1979]. **With five units these intervals are unreliable**; we complement them, post hoc and exploratorily, with an exact sign-flip permutation test whose smallest attainable two-sided p-value is {{pmin}}. Online tracking: IDF1 [@ristani2016] and identity switches; HOTA [@luiten2021] and the CLEAR metrics [@bernardin2008] are not implemented.

# 6. Results

All values come exclusively from the exports of the sealed test runs: simulation `6c1c41e33bf46acb`, KITTI `e7ff2fb0c26c32e2`.

## 6.1 Simulation (H2)

On the heteroscedastic scenario ({{sim_all_frames}} eligible frames per method, 5 scenes) the mean error is {{s_err3_fixed}} px (fixed R), {{s_err3_confidence}} px (confidence R) and {{s_err3_learned}} px (learned R). The learned model's error reduction over the best baseline (confidence) is {{h2_diff_confidence}} px, 95 % CI {{h2_ci_confidence}} (includes 0); over fixed R it is {{h2_diff_fixed}} px, CI {{h2_ci_fixed}}. The relative gain over the best baseline is {{h2_gain}} % (threshold 5 %) and the coverage-gap improvement {{h2_gap_impr}} pp (threshold +2 pp). **H2 is not supported.** The degraded subset of this scenario ({{sim_deg_frames}} frames, exploratory) gives {{sd_err_fixed}} / {{sd_err_confidence}} / {{sd_err_learned}} px, a gain of {{h2d_gain}} %: not supported. Outside the heteroscedastic scenario (40 units) the gain is {{h2_nonhetero_gain}} %; over all 45 units, {{h2_pooled_gain}} %. The spread of error across the five network initialisations is small (standard deviation {{sim_seed_std}} px). Among the exploratory ablations, the error is {{abl_err_abl_noimage}} px without sharpness and brightness, {{abl_err_abl_noscore}} px without score and {{abl_err_abl_const}} px for a constant learned R, the latter showing the smallest coverage gap ({{abl_gap_abl_const}} pp versus {{abl_gap_learned}} pp for the full model).

## 6.2 KITTI (H1)

{{tab_main}}

: Table 2. Main results (unweighted mean over units; coverage = fraction; gap in pp; missing = eligible frames without prediction). Units: 5 scenes (simulation), 5 test sequences (KITTI).

On the degraded subset ({{h1_n_deg_traj}} degraded trajectories, the ≥ 30 sample-size condition being met only just), the mean per-sequence error is {{k_err_fixed}} px (fixed R), {{k_err_confidence}} px (confidence R) and {{k_err_learned}} px (learned R). The learned model's error reduction is {{h1_diff_fixed}} px against fixed R (95 % CI {{h1_ci_fixed}}) and {{h1_diff_confidence}} px against confidence R (CI {{h1_ci_confidence}}); the negative sign means the learned model is worse. The gain over the best baseline is {{h1_gain}} % and the coverage-gap improvement {{h1_gap_impr}} pp. **H1 is not supported**: the sample is sufficient under the pre-registered criterion and the thresholds are not met. On all frames (exploratory) the errors are {{ka_err_fixed}} / {{ka_err_confidence}} / {{ka_err_learned}} px. Online tracking (H3, diagnostic) does not degrade: ΔIDF1 = {{kitti_h3_idf1_fixed}} against fixed R and {{kitti_h3_idf1_confidence}} against confidence R; identity switches per sequence: {{kitti_h3_sw_fixed}} and {{kitti_h3_sw_confidence}}.

![](../../figures/png/fig_results_kitti_en.png){width=100%}

*Figure 2. KITTI, test, degraded subset. Dots: sequences; grey lines: pairings; diamond and bar: mean and 95 % bootstrap CI (n = 5, unreliable).*

{{tab_kitti_seq}}

: Table 3. KITTI, test, degraded subset: error per sequence. Sequence 0010 has two trajectories and the learned model's error varies across initialisations (standard deviation {{kx_seed_sd_deg}} px on this subset; {{kitti_seed_std_0010}} px on all frames).

![](../../figures/png/fig_results_sim_en.png){width=100%}

*Figure 3. Heteroscedastic simulation, test: error and coverage gap per scene.*

## 6.3 Complementary analyses (exploratory, post hoc)

**Exact permutation.** Table 4 reports exact sign-flip tests on the paired error differences.

 {{tab_perm}}

: Table 4. Exact sign-flip permutation test on paired error differences (baseline − learned; positive = learned better). With n = 5 the smallest attainable two-sided p-value is {{pmin}}.

In simulation the learned model beats fixed R on all five scenes (two-sided p = {{ds_p_err_fixed}}, the minimum attainable with five units) but not the confidence rule (p = {{ds_p_err_confidence}}). On KITTI no comparison approaches a difference favouring the learned model.

**Sensitivity to Q (validation only).** For five values of Q the baselines are re-tuned on validation and the network is unchanged (Figure 4). On validation the learned model has the lowest error for {{sens_k_wins_err}} of {{sens_nq}} values of Q (KITTI) and {{sens_s_wins_err}} of {{sens_nq}} (heteroscedastic simulation), but its calibration is worse at small Q: coverage gap {{sens_k_3_gap_learned}} pp versus {{sens_k_3_gap_fixed}} (fixed R) at Q = 3 on KITTI. At Q = 30,000 on KITTI the validation error is {{sens_k_30000_err_fixed}} / {{sens_k_30000_err_confidence}} / {{sens_k_30000_err_learned}} px (fixed / confidence / learned), whereas on the test set (all frames) it is {{ka_err_fixed}} / {{ka_err_confidence}} / {{ka_err_learned}} px: the validation advantage does not transfer.

![](../../figures/png/fig_sensitivity_q_en.png){width=100%}

*Figure 4. Sensitivity to Q on validation (KITTI: 3 sequences; heteroscedastic simulation: 4 seeds). Baselines re-tuned in-sample (biased in their favour).*

**Box-convention bias.** Over the {{res_n}} detection-minus-truth residuals of KITTI *training* data, the mean is ({{res_mean_u}}, {{res_mean_v}}) px, the standard deviation ({{res_std_u}}, {{res_std_v}}) px, and the root-mean-square norm {{res_rms_total}} px, reduced to {{res_rms_after_removing_mean}} px after removing the mean (Figure 5). A substantial part of the error is therefore structural, beyond the reach of a measurement variance.

![](../../figures/png/fig_residuals_kitti_train_en.png){width=100%}

*Figure 5. Detection-minus-truth residuals, KITTI training data. Red line: mean.*

**One-sequence dependence and KITTI ablations (exploratory, post hoc).** Sequence 0010 has only 13 degraded frames (two trajectories) but weighs one fifth of the unweighted mean, and the learned model is poor there. Removing it, the difference learned − fixed becomes {{kx_loo_fixed}} px and learned − confidence {{kx_loo_conf}} px on the degraded subset (negative: learned better), whereas removing any other sequence worsens the learned model by 1.5 to 2.1 px. The sign of the KITTI result therefore depends on one sequence and should not be read as evidence that the learned model is worse. The KITTI ablations (degraded subset) give {{kx_abl_const_deg}} px for the constant-learned-variance ablation, {{kx_abl_noimage_deg}} px without image cues and {{kx_abl_noscore_deg}} px without the score, against {{k_err_learned}} px for the full model: the constant variance is better than every baseline ({{k_err_fixed}} and {{k_err_confidence}} px), i.e. the cues do not help on KITTI.

## 6.4 Pre-specified extensions (E1–E3, run after the internal review)

To address limits raised by the internal review, three extensions were specified in `docs/protocole-extensions.md` and committed *before* execution (commits `22927e0` and `eebf416`). They do not replace the sealed decisions on H1 and H2.

**E1 — more simulation seeds.** With the sealed models and settings, 60 new seeds (3001–3060, disjoint from training, validation and test) of the heteroscedastic scenario ({{e1_frames}} eligible frames per method) give mean errors of {{e1_err3_fixed}}, {{e1_err3_confidence}} and {{e1_err3_learned}} px (fixed, confidence, learned). The paired differences (baseline − learned; positive means the learned model is better) are {{e1_diff_fixed}} px against fixed R (bootstrap 95 % CI {{e1_ci_fixed}}) and {{e1_diff_confidence}} px against confidence R (CI {{e1_ci_confidence}}). The gain over the best baseline is {{e1_gain}} % and the coverage-gap change {{e1_gapimpr}} pp: **H2 is not supported with {{e1_n}} units either**. On the degraded subset (exploratory) the learned model is better than fixed R by {{e1d_diff_fixed}} px (CI {{e1d_ci_fixed}}) and close to the confidence rule ({{e1d_diff_confidence}} px, CI {{e1d_ci_confidence}}); degraded coverage gaps are {{e1d_gap_fixed}} / {{e1d_gap_confidence}} / {{e1d_gap_learned}} pp.

**E2 — equivalence tests (TOST).** The margin was set to ±5 % of the compared baseline's mean error (±2 pp for the coverage gap), α = 0.05 (Table 5). With 60 seeds, the learned model is *equivalent* within ±5 % to both baselines on the all-frames error (90 % CI against fixed R {{e1_tost_ci_fixed}} px, margin {{e1_tost_m_fixed}} px; against confidence R {{e1_tost_ci_confidence}} px, margin {{e1_tost_m_confidence}} px). The data thus rule out a gain of 5 % or more: this is a positive statement of a small effect, not merely an absence of significance. On the degraded subset the learned model is better than fixed R beyond the margin and equivalent to the confidence rule. With five units (sealed simulation and KITTI) most verdicts are inconclusive, as expected from the low power.

{{tab_tost}}

: Table 5. Equivalence tests (TOST, α = 0.05) on paired error differences (baseline − learned, px); equivalence if the 90 % CI lies within ± margin (± 5 % of the baseline's mean error). Results with n = 5 are mostly inconclusive.

![](../../figures/png/fig_equivalence_e1_en.png){width=100%}

*Figure 6. E1: per-seed paired differences in error (baseline − learned, 60 seeds). Green band: equivalence margin ±5 % of the baseline's mean error; red: mean and 90 % CI. Both intervals lie inside the band.*

**E3 — bias correction before the test.** The mean training residual (detection − ground truth), ({{e3_bu}} ; {{e3_bv}}) px over {{e3_nres}} matches, was estimated on the training set only and subtracted from every detected box for all methods; tuning and the MLP were redone on the corrected training and validation data (Q = {{e3_q}}, fixed σ = {{e3_sigma_fixed}} px, (σ₀ ; g) = {{e3_conf}}, degraded threshold {{e3_thr}}). The KITTI test set had already been read once, so this is an exploratory second pass. On the degraded subset ({{e3_ndeg}} trajectories) the errors are {{e3d_err_fixed}} / {{e3d_err_confidence}} / {{e3d_err_learned}} px, and {{e3_err_fixed}} / {{e3_err_confidence}} / {{e3_err_learned}} px on all frames. The learned model remains behind the best baseline (gain {{e3d_gain}} %, coverage-gap change {{e3d_gapimpr}} pp), and all comparisons are inconclusive (Table 5; bootstrap CI against fixed R {{e3d_ci_fixed}} px). Without sequence 0010 the differences learned − fixed and learned − confidence are {{e3_loo_fixed}} and {{e3_loo_conf}} px. The correction did not reduce the unit-mean errors of the baselines compared with the uncorrected run ({{k_err_fixed}} / {{k_err_confidence}} px for fixed and confidence on the degraded subset), so the bias does not by itself explain the KITTI result; with five sequences, the question remains open.

# 7. Analysis of the results

Three observations emerge. (1) The network yields no pre-registered gain in simulation although the bench is built so that the cues are informative; a possible, untested explanation is that the score-based rule already captures most of the usable information. (2) On KITTI the learned model is worse than both baselines in mean per-sequence error, though the very wide intervals do not exclude equality. (3) Coverage gaps remain large for all methods on KITTI; the comparison of methods may be dominated by the structure of the detection bias rather than by the predicted variance (an untested interpretation; see §8).

# 8. Scientific discussion

**Why this result?** We cannot determine it; we state hypotheses *not tested* on the test set and flag what the exploratory analyses suggest. (a) A large Q (3,000 in simulation; 30,000 on KITTI, at the grid edge) brings the filter close to the raw measurement and reduces the influence of R; yet the sensitivity analysis on validation shows an error advantage for the learned model at most values of Q that does not transfer to the test set: three validation sequences are too few to separate a real improvement from a fit to those sequences, all the more so as early stopping uses the same data. (b) A constant box-convention bias (≈ {{res_mean_u}} px in $u$) cannot be corrected by R. (c) With five units power is low: absence of significance does not prove absence of effect; with 60 simulation seeds (E1, E2) equivalence within ±5 % is established, but not on KITTI.

**Cautious reading.** The finding is "not supported, with uncertainty", not "null effect". The simulated gain over fixed R ({{h2_diff_fixed}} px, five scenes out of five) suggests that making R depend on cues helps relative to a constant, but not relative to a simple rule.

# 9. Comparison with existing work

Our results do not contradict work that learns filter components [@revach2022; @haarnoja2016] or adapts measurement noise [@ulreich2024]: those address other settings (partially known dynamics, 3D, different metrics and datasets) and we did not reproduce their methods. The limited novelty is a pre-registered, controlled 2D-pixel test against a score-based confidence rule in which the advantage does not appear. No numerical comparison with the literature is given since protocols are not aligned.

Table 6 positions this study against the closest related work. Characterisations are conservative, based on the titles and abstracts of the cited papers, and do not reproduce their results.

| Work | Learned component | Output used by the filter | Setting | Comparison with a score-based rule |
|---|---|---|---|---|
| Mehra [@mehra1970] | none (adaptive estimation) | noise covariances | linear systems | not applicable |
| KalmanNet [@revach2022] | gain (RNN) | Kalman gain | partially known dynamics | not studied |
| Klein et al. [@klein2022] | gain network and uncertainty | state uncertainty | data-driven filtering | not studied |
| Backprop KF [@haarnoja2016] | noise models, end to end | measurement and process noise | vision-based state estimation | not studied |
| Ulreich et al. [@ulreich2024] | adaptive measurement noise | measurement noise | 3D tracking | not detailed here |
| SORT, Deep SORT, ByteTrack, OC-SORT [@bewley2016; @wojke2017; @zhang2022; @cao2023] | none | fixed noise (score used for association) | 2D multi-object tracking | not applicable |
| AB3DMOT, Chiu et al. [@weng2020; @chiu2021] | none or probabilistic | fixed or estimated covariances | 3D tracking | not detailed here |
| Kendall and Gal [@kendall2017]; Nix and Weigend [@nix1994] | variance regression | predictive variance | regression, vision | not applicable |
| **This study** | diagonal R from detection features (MLP) | R only; Q, P0, detector shared | 2D pixels, simulation and KITTI | yes, sealed protocol |

: Table 6. Related work compared with this study. "Not studied" and "not detailed here" mean that we did not verify the point, not that the work lacks it.

# 10. Limitations

Five units per domain in the sealed protocol (E1 used 60 simulation seeds, but KITTI stays at five sequences); three validation sequences; Q selected on position NLL while the outcome is error, and, in simulation, validation error alone would have favoured Q = 300 rather than 3,000; the Q grid extended twice in simulation but not on KITTI, where the optimum sits at the edge, so that the filter nearly reproduces the raw detections and the effect of R is attenuated by design; a constant-velocity image-plane model ignoring ego-motion, which plausibly explains the large Q; a percentile bootstrap on five values, whose interval is confined to the range of the data (hence the exact permutation test); an H1 "degraded" subset that contains every test trajectory; a single detector; oracle-locked association; ground-truth velocity by finite difference (not reported); HOTA not implemented; a KITTI degradation threshold so high that all test trajectories are "degraded"; Q at the grid edge on KITTI; box-convention bias (a pre-test correction, E3, did not change the verdict, with five sequences); one simulation generator whose cues are informative by construction; GPU checkpoints not bit-reproducible.

# 11. Threats to validity

*Internal*: tuning and early stopping on the same validation data; baselines re-tuned in-sample in the sensitivity analysis; several subsets (only the primary subset is confirmatory). *Construct*: definition of "degraded"; symmetric coverage gap; error measured against an annotation, not a physical truth. *External*: training sequences of the KITTI benchmark, one camera, an assumed 10 Hz rate; generalisation not assessed. *Conclusion*: low power, bootstrap intervals fragile at n = 5, multiple comparisons. *Reproducibility*: non-deterministic GPU; retraining invalidates the seal.

# 12. Research perspectives

New, non-retroactive hypotheses: (i) correct the box-convention bias before estimating R; (ii) regime-dependent Q; (iii) more sequences and another dataset to increase power; (iv) online association and HOTA; (v) richer variance models (non-diagonal, heavy-tailed).

# 13. Conclusion

In this controlled test bed, an R predicted by a network from detection cues does not improve, against pre-registered thresholds, error or calibration relative to a fixed R or a confidence rule: H2 (simulation) and H1 (KITTI) are not supported. The sample sizes and limitations above preclude concluding that no effect exists in general. Nothing here concerns in-vehicle use.

# 14. Code and data availability

Code, configurations, research journal and generation scripts: project repository (`adas-incertitude-suivi`). The simulation protocol was sealed at commit `04886c9158a376fdb80a9d24634ab98fdde19e69`; the KITTI protocol at commit `d3bfd3a`. Exports: `paper/tables/` (SHA-256 of the raw simulation CSV `d1225d95…0ddf`, of the KITTI CSV `09062235…e303`). Extension protocol (`docs/protocole-extensions.md`, commit `22927e0`) and raw exports `publication/tables/e1_*`, `e3_*`. Checkpoints (≈ 10 kB) and fingerprints: `publication/supplementary-materials/`. KITTI data are not redistributed (CC BY-NC-SA 3.0) and must be downloaded separately. Figures and tables are regenerated by `publication/scripts/`.

# 15. Funding and conflicts of interest

**Funding and conflicts of interest**: no funding; no conflicts of interest.

**Author contribution** (CRediT): Blek Gedeon — conceptualisation, supervision, validation, writing (review and editing), responsibility for the whole content.

**Declaration of generative-AI assistance**: the generative AI assistant Claude (Anthropic) assisted with code implementation, running the analyses, literature search and verification, and drafting, under the author's direction. In line with common editorial policies, an AI tool is not an author because it cannot take responsibility for the content. The author reviewed the whole work and is solely accountable for it; results come from traceable runs (§14).

# References {-}

::: {#refs}
:::

# Appendix A. Simulation results per scenario {-}

{{tab_sim_scen}}

: Table A1. Simulation, test: mean error per scenario and method (all frames, 5 scenes per scenario).

# Appendix B. Hyperparameters and settings {-}

{{tab_hyper}}

: Table B1. Retained tracker settings (selected on validation by position NLL; test data not used).

{{tab_grids}}

: Table B2. Search grids, training settings, seeds and statistical settings. The Q grid reached its upper edge (30,000) on KITTI; in simulation it had been extended twice before sealing.

# Appendix C. Pseudocode {-}

```text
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
