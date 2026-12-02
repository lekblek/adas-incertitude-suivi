"""Vérifie que chaque nombre-clé de l'article correspond aux exports (sans réexécuter l'expérience)."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

RUN = "6c1c41e33bf46acb"


def _row(rows: list[dict], **kw: str) -> dict:
    return next(r for r in rows if all(r[k] == v for k, v in kw.items()))


def verify(paper_dir: Path = Path("paper")) -> list[tuple[str, bool, str]]:
    t = paper_dir / "tables"
    text = (paper_dir / "article.md").read_text(encoding="utf-8")
    res: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        res.append((name, bool(ok), detail))

    allr = list(csv.DictReader((t / "test_means_all.csv").read_text(encoding="utf-8").splitlines()))
    deg = list(csv.DictReader((t / "test_means_degraded.csv").read_text(encoding="utf-8").splitlines()))
    abl = list(csv.DictReader((t / "test_ablations_hetero.csv").read_text(encoding="utf-8").splitlines()))
    an = json.loads((t / f"sim_test_analysis_{RUN}.json").read_text(encoding="utf-8"))

    def fr(x: float, nd: int = 2) -> str:
        return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")

    for m in ("fixed", "confidence", "learned"):
        r = _row(allr, scenario="hetero", method=m, subset="all")
        check(f"err {m}", fr(float(r["mean_l2_px"]), 3) in text, fr(float(r["mean_l2_px"]), 3))
        check(f"gap {m}", fr(float(r["coverage_gap_pp"])) in text, fr(float(r["coverage_gap_pp"])))
        check(f"n frames {m}", int(float(r["n_eligible_frames_total"])) == 2250, r["n_eligible_frames_total"])
    for m in ("fixed", "confidence", "learned"):
        r = _row(deg, scenario="hetero", method=m, subset="degraded")
        check(f"deg err {m}", fr(float(r["mean_l2_px"])) in text, fr(float(r["mean_l2_px"])))
    r = _row(abl, method="abl_const")
    check("abl const gap", fr(float(r["coverage_gap_pp"])) in text, fr(float(r["coverage_gap_pp"])))
    d = an["decisions"]["H2_primary_hetero_all"]
    check("H2 verdict", d["decision"] == "non_soutenue" and "non soutenue" in text, d["decision"])
    check("gain 0,18 %", fr(d["gain_vs_best"] * 100) in text, fr(d["gain_vs_best"] * 100))
    check("gap improv -0,94", fr(d["gap_improvement_pp_vs_best"]) in text, fr(d["gap_improvement_pp_vs_best"]))
    check("seed std", fr(an["learned_seed_dispersion_hetero"]["std"], 3) in text, "")
    h3 = an["h3_online"]
    check("dIDF1 fixed", fr(h3["fixed"]["mean_delta_idf1"], 3) in text, fr(h3["fixed"]["mean_delta_idf1"], 3))
    check("dIDF1 conf", fr(h3["confidence"]["mean_delta_idf1"], 3) in text, fr(h3["confidence"]["mean_delta_idf1"], 3))
    raw = hashlib.sha256((t / f"sim_test_raw_{RUN}.csv").read_bytes()).hexdigest()
    check("hash csv brut", raw == an["raw_csv_sha256"] and raw in text, raw[:12])
    kr = "e7ff2fb0c26c32e2"
    kan = json.loads((t / f"kitti_test_analysis_{kr}.json").read_text(encoding="utf-8"))
    kd = kan["decisions"]["degraded"]
    check("H1 verdict", kd["decision"] == "non_soutenue" and "H1 n'est pas soutenue" in text, kd["decision"])
    check("gain H1", fr(kd["gain_vs_best"] * 100, 1) in text, fr(kd["gain_vs_best"] * 100, 1))
    check("n traj dégradées", f"{kd['n_degraded_trajectories']} trajectoires" in text, str(kd["n_degraded_trajectories"]))
    for m in ("fixed", "confidence", "learned"):
        rr = [r for r in kan["means_degraded"] if r["method"] == m]
        e = sum(r["mean_l2_px"] for r in rr) / len(rr)
        g = sum(r["coverage_gap_pp"] for r in rr) / len(rr)
        check(f"kitti err {m}", fr(e) in text, fr(e))
        check(f"kitti gap {m}", fr(g) in text, fr(g))
    check("hash csv kitti", hashlib.sha256((t / f"kitti_test_raw_{kr}.csv").read_bytes()).hexdigest() in text, "")
    return res


def main() -> int:
    import sys

    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    bad = 0
    for name, ok, detail in verify():
        print(("OK  " if ok else "FAIL"), name, detail)
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
