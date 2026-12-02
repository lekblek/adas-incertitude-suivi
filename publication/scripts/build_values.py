"""Construit (a) le dictionnaire des valeurs {{clé}} et (b) les tableaux Markdown, par langue, depuis les exports."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml
from pubdata import LABELS, METHODS, fmt, per_unit


def _mean(vals: dict[str, float]) -> float:
    return float(np.mean(list(vals.values())))


def values(d: dict, lang: str) -> dict[str, str]:
    f = lambda x, nd=2, sign=False: fmt(x, nd, lang, sign)
    ci = lambda lo, hi, nd=2: (f"[{f(lo, nd)} ; {f(hi, nd)}]" if lang == "fr" else f"[{f(lo, nd)}, {f(hi, nd)}]")
    v: dict[str, str] = {}
    sa, ka = d["sim_an"], d["kitti_an"]
    for tag, rows, scen, sub in (("s", d["sim_raw"], "hetero", "all"), ("sd", d["sim_raw"], "hetero", "degraded"),
                                 ("k", d["kitti_raw"], None, "degraded"), ("ka", d["kitti_raw"], None, "all")):
        e = per_unit(rows, scen, sub, "mean_l2")
        g = per_unit(rows, scen, sub, "coverage_gap_pp")
        c = per_unit(rows, scen, sub, "cov95")
        m = per_unit(rows, scen, sub, "miss_rate")
        for meth in METHODS:
            v[f"{tag}_err_{meth}"] = f(_mean(e[meth]), 2)
            v[f"{tag}_err3_{meth}"] = f(_mean(e[meth]), 3)
            v[f"{tag}_gap_{meth}"] = f(_mean(g[meth]), 2)
            v[f"{tag}_gap1_{meth}"] = f(_mean(g[meth]), 1)
            v[f"{tag}_cov_{meth}"] = f(_mean(c[meth]), 3)
            v[f"{tag}_miss_{meth}"] = f(100 * _mean(m[meth]), 2)
        v[f"{tag}_n_units"] = str(len(e["fixed"]))
    # décisions
    h2 = sa["decisions"]["H2_primary_hetero_all"]
    h2d = sa["decisions"]["H2_primary_hetero_degraded"]
    h1 = ka["decisions"]["degraded"]
    h1a = ka["decisions"]["all"]
    v["h2_gain"] = f(100 * h2["gain_vs_best"], 2)
    v["h2_gap_impr"] = f(h2["gap_improvement_pp_vs_best"], 2, True)
    v["h2d_gain"] = f(100 * h2d["gain_vs_best"], 1, True)
    v["h2_nonhetero_gain"] = f(100 * sa["decisions"]["exploratory_non_hetero_scenarios"]["gain_vs_best"], 2, True)
    v["h2_pooled_gain"] = f(100 * sa["decisions"]["pooled_all_scenarios_all"]["gain_vs_best"], 2, True)
    for b in ("fixed", "confidence"):
        v[f"h2_diff_{b}"] = f(h2["details"][b]["err_diff_px"], 3, True)
        v[f"h2_ci_{b}"] = ci(*h2["details"][b]["err_ci"], 3)
        v[f"h1_diff_{b}"] = f(h1["details"][b]["err_diff_px"], 2, True)
        v[f"h1_ci_{b}"] = ci(*h1["details"][b]["err_ci"], 2)
        v[f"h1_gapci_{b}"] = ci(*h1["details"][b]["gap_ci"], 1)
    v["h1_gain"] = f(100 * h1["gain_vs_best"], 1, True)
    v["h1_gap_impr"] = f(h1["gap_improvement_pp_vs_best"], 1, True)
    v["h1a_gain"] = f(100 * h1a["gain_vs_best"], 1, True)
    v["h1_n_deg_traj"] = str(h1["n_degraded_trajectories"])
    v["sim_seed_std"] = f(sa["learned_seed_dispersion_hetero"]["std"], 3)
    v["kitti_seed_std_0010"] = f(ka["learned_seed_dispersion"]["0010"]["std"], 1)
    for tag, an in (("sim", sa), ("kitti", ka)):
        for b in ("fixed", "confidence"):
            v[f"{tag}_h3_idf1_{b}"] = f(an["h3_online"][b]["mean_delta_idf1"], 3, True)
            v[f"{tag}_h3_sw_{b}"] = f(an["h3_online"][b]["mean_delta_id_switches"], 2, True)
    # fréquences d'images
    hd = [r for r in d["sim_means_deg"] if r["scenario"] == "hetero" and r["method"] == "fixed"][0]
    v["sim_deg_frames"] = str(int(float(hd["n_eligible_frames_total"])))
    ha = [r for r in d["sim_means_all"] if r["scenario"] == "hetero" and r["method"] == "fixed"][0]
    v["sim_all_frames"] = str(int(float(ha["n_eligible_frames_total"])))
    ab = {r["method"]: r for r in d["sim_abl"]}
    for k in ("learned", "abl_const", "abl_noimage", "abl_noscore"):
        v[f"abl_err_{k}"] = f(float(ab[k]["mean_l2_px"]), 3)
        v[f"abl_gap_{k}"] = f(float(ab[k]["coverage_gap_pp"]), 2)
    ks = [r for r in d["kitti_seq"] if r["method"] == "fixed" and r["subset"] == "all"]
    v["kitti_frames_all"] = str(int(sum(float(r["n_eligible_frames"]) for r in ks)))
    v["kitti_tracks_all"] = str(int(sum(float(r["n_tracks"]) for r in ks)))
    # diagnostics
    dg = d["diag"]
    for blk, tag in (("sim_hetero_all", "ds"), ("kitti_degraded", "dk"), ("kitti_all", "dka")):
        for b in ("fixed", "confidence"):
            v[f"{tag}_p_err_{b}"] = f(dg[blk][f"err_vs_{b}"]["p_two_sided"], 3)
            v[f"{tag}_p1_err_{b}"] = f(dg[blk][f"err_vs_{b}"]["p_one_sided_better"], 3)
    v["pmin"] = f(dg["kitti_degraded"]["err_vs_fixed"]["min_attainable_two_sided"], 4)
    r = dg["kitti_train_residuals_px"]
    for k, nd in (("mean_u", 1), ("mean_v", 1), ("std_u", 1), ("std_v", 1), ("rms_total", 2), ("rms_after_removing_mean", 2)):
        v[f"res_{k}"] = f(r[k], nd)
    v["res_n"] = str(r["n"])
    # analyses KITTI complémentaires
    kx = d["kx"]
    lo = kx["leave_one_out_degraded"]["0010"]
    v["kx_loo_fixed"] = f(lo["learned_minus_fixed"], 2, True)
    v["kx_loo_conf"] = f(lo["learned_minus_confidence"], 2, True)
    for k in ("const", "noimage", "noscore"):
        v[f"kx_abl_{k}_deg"] = f(kx["ablations_degraded"][f"abl_{k}"], 2)
    v["kx_seed_sd_deg"] = f(kx["seed_sd_0010_degraded"], 1)
    # ---- extensions E1 (60 graines), E2 (TOST), E3 (biais corrigé)
    ex = d["ext"]
    def blk(tag, rows, scen, sub):
        e = per_unit(rows, scen, sub, "mean_l2")
        g = per_unit(rows, scen, sub, "coverage_gap_pp")
        for meth in METHODS:
            v[f"{tag}_err_{meth}"] = f(_mean(e[meth]), 2)
            v[f"{tag}_err3_{meth}"] = f(_mean(e[meth]), 3)
            v[f"{tag}_gap_{meth}"] = f(_mean(g[meth]), 2)
    blk("e1", d["e1_raw"], "hetero", "all")
    blk("e1d", d["e1_raw"], "hetero", "degraded")
    blk("e3", d["e3_raw"], None, "all")
    blk("e3d", d["e3_raw"], None, "degraded")
    blk("e3v", d["e3v_raw"], None, "all")
    blk("e3vd", d["e3v_raw"], None, "degraded")
    v["e1_n"] = str(ex["e1"]["all"]["n_units"])
    v["e1_frames"] = str(int(float(ex["e1"]["all"]["means"][0]["n_eligible_frames_total"])))
    for tag, an in (("e1", ex["e1"]["all"]), ("e1d", ex["e1"]["degraded"]), ("e3", ex["e3_test"]["all"]),
                    ("e3d", ex["e3_test"]["degraded"])):
        dec = an["decision"]
        v[f"{tag}_gain"] = f(100 * dec["gain_vs_best"], 1, True)
        v[f"{tag}_gapimpr"] = f(dec["gap_improvement_pp_vs_best"], 1, True)
        for b in ("fixed", "confidence"):
            v[f"{tag}_diff_{b}"] = f(dec["details"][b]["err_diff_px"], 3, True)
            v[f"{tag}_ci_{b}"] = ci(*dec["details"][b]["err_ci"], 3)
            te = an["equivalence"][b]["error"]
            v[f"{tag}_tost_ci_{b}"] = ci(*te["ci90"], 3)
            v[f"{tag}_tost_m_{b}"] = f(te["margin"], 3)
            tg = an["equivalence"][b]["coverage_gap"]
            v[f"{tag}_tostgap_ci_{b}"] = ci(*tg["ci90"], 2)
    for key, tg in (("ss", ex["tost_sealed_sim_hetero_all"]), ("sk", ex["tost_sealed_kitti_degraded"]),
                    ("ska", ex["tost_sealed_kitti_all"])):
        for b in ("fixed", "confidence"):
            te = tg[b]["error"]
            v[f"{key}_tost_ci_{b}"] = ci(*te["ci90"], 3 if key == "ss" else 2)
            v[f"{key}_tost_m_{b}"] = f(te["margin"], 3 if key == "ss" else 2)
    bu, bv = ex["e3_pipeline"]["bias_px"]
    v["e3_bu"], v["e3_bv"] = f(bu, 1), f(bv, 1)
    v["e3_nres"] = str(ex["e3_pipeline"]["n_train_residuals"])
    tn = ex["e3_tuned"]
    v["e3_q"] = f"{tn['tracker']['kalman']['q']:.0f}"
    v["e3_sigma_fixed"] = f(tn["fixed"]["sigma_px"], 1)
    v["e3_conf"] = f"{f(tn['confidence']['sigma_px'], 1)} ; {f(tn['confidence']['gain'], 1)}"
    v["e3_thr"] = f(tn["degraded_score_threshold"], 3)
    v["e3_ndeg"] = str(ex["e3_n_deg_traj"])
    lo3 = ex["e3_loo"]["degraded"]["0010"]
    v["e3_loo_fixed"] = f(lo3["learned_minus_fixed"], 2, True)
    v["e3_loo_conf"] = f(lo3["learned_minus_confidence"], 2, True)
    kt = yaml.safe_load((Path(__file__).resolve().parents[2] / "configs/tracking/tuned_kitti_v1.yaml").read_text(encoding="utf-8"))
    st = yaml.safe_load((Path(__file__).resolve().parents[2] / "configs/tracking/tuned_v1.yaml").read_text(encoding="utf-8"))
    for tag, c in (("hs", st), ("hk", kt)):
        v[f"{tag}_q"] = f"{c['tracker']['kalman']['q']:.0f}"
        v[f"{tag}_p0"] = " ; ".join(f(x, 0) for x in c["tracker"]["kalman"]["p0_std"])
        v[f"{tag}_sigma"] = f(c["fixed"]["sigma_px"], 1)
        v[f"{tag}_conf"] = f"{f(c['confidence']['sigma_px'], 1)} ; {f(c['confidence']['gain'], 1)}"
        v[f"{tag}_thr"] = f(c["degraded_score_threshold"], 3)
    # sensibilité
    for x in d["sens"]:
        dom = "k" if x["domain"].startswith("kitti") else "s"
        for met in ("err", "gap", "nll"):
            v[f"sens_{dom}_{int(float(x['q']))}_{met}_{x['method']}"] = f(float(x[met]), 2)
    for dom in ("k", "s"):
        wins = 0
        qs = sorted({int(float(x["q"])) for x in d["sens"]})
        for q in qs:
            sel = {x["method"]: float(x["err"]) for x in d["sens"]
                   if (x["domain"].startswith("kitti")) == (dom == "k") and int(float(x["q"])) == q}
            wins += sel["learned"] < min(sel["fixed"], sel["confidence"])
        v[f"sens_{dom}_wins_err"] = str(wins)
        v["sens_nq"] = str(len(qs))
    return v


def tables(d: dict, lang: str) -> dict[str, str]:
    f = lambda x, nd=2: fmt(x, nd, lang)
    L = LABELS[lang]
    t: dict[str, str] = {}
    fr = lang == "fr"

    def md(head: list[str], rows: list[list[str]], left: int = 1) -> str:
        """Tableau pipe ; largeurs relatives proportionnelles au contenu ; `left` premières colonnes alignées à gauche."""
        n = len(head)
        w = [max(len(head[i]), *(len(r[i]) for r in rows)) for i in range(n)]
        w = [min(max(x, 11), 34) for x in w]
        tot = sum(w)
        dash = [max(4, round(100 * x / tot)) for x in w]
        sep = "|".join(("-" * dash[i] + (":" if i >= left else "")) if i >= left else (":" + "-" * dash[i]) for i in range(n))
        out = ["| " + " | ".join(head) + " |", "|" + sep + "|"]
        out += ["| " + " | ".join(r) + " |" for r in rows]
        return chr(10).join(out)

    # T1 : résultats principaux, 2 domaines
    head = ["Domaine / sous-ensemble" if fr else "Domain / subset", "Méthode" if fr else "Method",
            "Erreur (px)" if fr else "Error (px)", "Couverture 95 %" if fr else "95 % coverage",
            "Écart (pp)" if fr else "Gap (pp)", "Manques (%)" if fr else "Missing (%)"]
    rows = []
    for tag, name in (("s", "Simulation, hétéroscédastique, toutes images" if fr else "Simulation, heteroscedastic, all frames"),
                      ("k", "KITTI, test, dégradé (primaire)" if fr else "KITTI, test, degraded (primary)"),
                      ("ka", "KITTI, test, toutes images (exploratoire)" if fr else "KITTI, test, all frames (exploratory)")):
        src = d["sim_raw"] if tag == "s" else d["kitti_raw"]
        sub = "degraded" if tag == "k" else "all"
        scen = "hetero" if tag == "s" else None
        e, g = per_unit(src, scen, sub, "mean_l2"), per_unit(src, scen, sub, "coverage_gap_pp")
        c, m = per_unit(src, scen, sub, "cov95"), per_unit(src, scen, sub, "miss_rate")
        for i, meth in enumerate(METHODS):
            rows.append([name if i == 0 else "", L[meth], f(_mean(e[meth])), f(_mean(c[meth]), 3),
                         f(_mean(g[meth])), f(100 * _mean(m[meth]))])
    t["tab_main"] = md(head, rows, left=2)
    # T2 : par séquence KITTI (dégradé)
    head = ["Séquence" if fr else "Sequence", "Traj." if fr else "Tracks", "Images éligibles" if fr else "Eligible frames"] + \
           [f"{L[m]} (px)" for m in METHODS]
    rows = []
    seqs = sorted({r["sequence"] for r in d["kitti_seq"]})
    for s in seqs:
        r = {x["method"]: x for x in d["kitti_seq"] if x["sequence"] == s and x["subset"] == "degraded"}
        rows.append([s, str(int(float(r["fixed"]["n_tracks"]))), str(int(float(r["fixed"]["n_eligible_frames"])))] +
                    [f(float(r[m]["mean_l2_px"])) for m in METHODS])
    t["tab_kitti_seq"] = md(head, rows)
    # T3 : split
    import json
    from pathlib import Path
    sp = json.loads((Path(__file__).resolve().parents[2] / "configs/protocol/splits_v2.json").read_text(encoding="utf-8"))
    el = sp["eligible_counts"]
    head = ["Partition" if fr else "Split", "Séquences" if fr else "Sequences", "Traj. éligibles" if fr else "Eligible tracks"]
    names = {"train": "Entraînement" if fr else "Training", "validation": "Validation", "test": "Test"}
    rows = [[names[k], ", ".join(sp["split"][k]), str(sum(el[i] for i in sp["split"][k]))] for k in ("train", "validation", "test")]
    rows.append(["Écartées (aucun piéton éligible)" if fr else "Excluded (no eligible pedestrian)",
                 ", ".join(sp["split"]["unused_no_eligible_pedestrian"]), "0"])
    t["tab_split"] = md(head, rows)
    # T4 : scénarios simulés, toutes méthodes
    head = ["Scénario" if fr else "Scenario"] + [f"{L[m]} (px)" for m in METHODS]
    rows = []
    for sc in sorted({r["scenario"] for r in d["sim_means_all"]}):
        r = {x["method"]: x for x in d["sim_means_all"] if x["scenario"] == sc}
        rows.append([sc] + [f(float(r[m]["mean_l2_px"])) for m in METHODS])
    t["tab_sim_scen"] = md(head, rows)
    # T5 : tests de permutation
    dg = d["diag"]
    head = ["Comparaison" if fr else "Comparison", "Δ erreur (px)" if fr else "Δ error (px)",
            "p bilatéral" if fr else "two-sided p", "p unilatéral" if fr else "one-sided p"]
    rows = []
    for blk, name in (("sim_hetero_all", "Simulation hétéro., toutes images" if fr else "Sim. hetero., all frames"),
                      ("kitti_degraded", "KITTI dégradé" if fr else "KITTI degraded"),
                      ("kitti_all", "KITTI toutes images" if fr else "KITTI all frames")):
        for b in ("fixed", "confidence"):
            x = dg[blk][f"err_vs_{b}"]
            rows.append([f"{name} — {L['learned']} / {L[b]}", f(x["mean_diff"], 3), f(x["p_two_sided"], 3),
                         f(x["p_one_sided_better"], 3)])
    t["tab_perm"] = md(head, rows, left=1)
    # T6 : TOST (E2)
    ex = d["ext"]
    verd = {"equivalent": "équivalent" if fr else "equivalent", "non_concluant": "non concluant" if fr else "inconclusive",
            "different_hors_marge": "différent (hors marge)" if fr else "different (outside margin)",
            "non_calculable": "—"}
    head = ["Analyse (n)" if fr else "Analysis (n)", "Comparaison" if fr else "Comparison",
            "Δ erreur (px)" if fr else "Δ error (px)", "IC 90 %" if fr else "90 % CI",
            "Marge (px)" if fr else "Margin (px)", "Verdict"]
    rows = []
    for key, name, n, nd in (
            ("tost_sealed_sim_hetero_all", "Simulation scellée, toutes images" if fr else "Sealed simulation, all frames", 5, 3),
            ("E1", "E1 : simulation, 60 graines, toutes images" if fr else "E1: simulation, 60 seeds, all frames", 60, 3),
            ("E1d", "E1 : sous-ensemble dégradé (exploratoire)" if fr else "E1: degraded subset (exploratory)", 60, 3),
            ("tost_sealed_kitti_degraded", "KITTI scellé, dégradé" if fr else "Sealed KITTI, degraded", 5, 2),
            ("E3", "E3 : KITTI corrigé, toutes images" if fr else "E3: bias-corrected KITTI, all frames", 5, 2)):
        eqv = (ex["e1"]["all"]["equivalence"] if key == "E1" else ex["e1"]["degraded"]["equivalence"] if key == "E1d"
               else ex["e3_test"]["all"]["equivalence"] if key == "E3" else ex[key])
        for i, b in enumerate(("fixed", "confidence")):
            te = eqv[b]["error"]
            rows.append([f"{name} ({n})" if i == 0 else "", f"{L['learned']} / {L[b]}", fmt(te["mean_diff"], nd, lang, True),
                         "[" + fmt(te["ci90"][0], nd, lang) + (" ; " if fr else ", ") + fmt(te["ci90"][1], nd, lang) + "]",
                         "± " + fmt(te["margin"], nd, lang), verd[te["verdict"]]])
    t["tab_tost"] = md(head, rows, left=2)
    # T7 : hyperparamètres
    def h(c, key):
        return c
    sc = yaml.safe_load((Path(__file__).resolve().parents[2] / "configs/tracking/tuned_v1.yaml").read_text(encoding="utf-8"))
    kc = yaml.safe_load((Path(__file__).resolve().parents[2] / "configs/tracking/tuned_kitti_v1.yaml").read_text(encoding="utf-8"))
    bc = ex["e3_tuned"]
    def row(label, fn):
        return [label, *[fn(c) for c in (sc, kc, bc)]]
    fm = lambda x, nd=1: fmt(float(x), nd, lang)
    head = ["Paramètre" if fr else "Parameter", "Simulation", "KITTI v1", "KITTI v1-bc (E3)"]
    rows = [
        row("Q (px²/s⁴)", lambda c: f"{c['tracker']['kalman']['q']:.0f}"),
        row("P₀ (σ_u, σ_v, σ_u̇, σ_v̇)", lambda c: " ; ".join(fm(x, 0) for x in c["tracker"]["kalman"]["p0_std"])),
        row("σ R fixe (px)" if fr else "σ fixed R (px)", lambda c: fm(c["fixed"]["sigma_px"])),
        row("σ₀ ; g (R confiance)" if fr else "σ₀ ; g (confidence R)", lambda c: f"{fm(c['confidence']['sigma_px'])} ; {fm(c['confidence']['gain'])}"),
        row("Seuil « dégradé » (score)" if fr else "“Degraded” score threshold", lambda c: fm(c["degraded_score_threshold"], 3)),
        row("max_gap (images)" if fr else "max_gap (frames)", lambda c: str(c["tracker"]["max_gap"])),
    ]
    t["tab_hyper"] = md(head, rows, left=1)
    # T8 : grilles et réglages communs
    head = ["Élément" if fr else "Item", "Valeur" if fr else "Value"]
    rows = [
        ["Grille Q (px²/s⁴)" if fr else "Q grid (px²/s⁴)", "3, 10, 30, 100, 300, 1 000, 3 000, 10 000, 30 000" if fr else "3, 10, 30, 100, 300, 1,000, 3,000, 10,000, 30,000"],
        ["Grille σ (R fixe)" if fr else "σ grid (fixed R)", "2, 3, 4, 6, 8"],
        ["Grille P₀ (position ; vitesse)" if fr else "P₀ grid (position; velocity)", "{5, 10, 20} × {15, 30, 60}"],
        ["Grille (σ₀ ; g)" if fr else "(σ₀; g) grid", "{1,5 ; 2 ; 3 ; 4} × {0 ; 1 ; 2 ; 4}" if fr else "{1.5, 2, 3, 4} × {0, 1, 2, 4}"],
        ["Critère de réglage" if fr else "Tuning criterion", "NLL de position, validation, association verrouillée" if fr else "Position NLL on validation, locked association"],
        ["MLP" if fr else "MLP", "7 entrées → 32 → 32 → 2, tanh, sortie sigmoïde bornée" if fr else "7 inputs → 32 → 32 → 2, tanh, bounded sigmoid output"],
        ["Optimiseur" if fr else "Optimiser", "Adam, pas 10⁻³, décroissance de poids 10⁻⁴, ≤ 300 époques, patience 25" if fr else "Adam, lr 10⁻³, weight decay 10⁻⁴, ≤ 300 epochs, patience 25"],
        ["Graines d'initialisation" if fr else "Initialisation seeds", "11, 23, 37, 53, 71"],
        ["Graines simulation (train / val / test / E1)" if fr else "Simulation seeds (train / val / test / E1)", "1001–1012 / 2001–2004 / 11, 23, 37, 53, 71 / 3001–3060"],
        ["Simulateur (hetero)" if fr else "Simulator (hetero)", "150 images, 3 piétons, 10 Hz, σ₀ = 2 px, g = 4, qualité AR(1) φ = 0,9, moyenne 0,7, 1242 × 375 px" if fr else "150 frames, 3 pedestrians, 10 Hz, σ₀ = 2 px, g = 4, AR(1) quality φ = 0.9, mean 0.7, 1242 × 375 px"],
        ["Porte de Mahalanobis (association en ligne)" if fr else "Mahalanobis gate (online association)", "χ² 2 ddl, 99 %" if fr else "χ², 2 d.o.f., 99 %"],
        ["Bootstrap" if fr else "Bootstrap", "B = 10 000, graine 20261202, unité = scène/séquence" if fr else "B = 10,000, seed 20261202, unit = scene/sequence"],
        ["Équivalence (E2)" if fr else "Equivalence (E2)", "TOST, α = 0,05, marges ±5 % (erreur), ±2 pp (couverture)" if fr else "TOST, α = 0.05, margins ±5 % (error), ±2 pp (coverage)"],
    ]
    t["tab_grids"] = md(head, rows, left=2)
    return t
