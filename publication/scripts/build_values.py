"""Construit (a) le dictionnaire des valeurs {{clé}} et (b) les tableaux Markdown, par langue, depuis les exports."""
from __future__ import annotations

import numpy as np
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
    return t
