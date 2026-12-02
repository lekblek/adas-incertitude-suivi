import numpy as np
import pytest
from PIL import Image

from adas_uncertainty.data.kitti import (
    SEQUENCE_IDS,
    KittiError,
    audit,
    compute_split,
    load_sequence,
    parse_labels,
    split_manifest,
)
from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.evaluation.matching import build_real_output
from adas_uncertainty.learning.dataset import from_real
from adas_uncertainty.sim.models import Detection, Scene


def _fake_kitti(root, n=12):
    (root / "image_02" / "0000").mkdir(parents=True)
    (root / "label_02").mkdir(parents=True)
    for i in range(n):
        Image.fromarray(np.zeros((375, 1242, 3), np.uint8)).save(root / "image_02" / "0000" / f"{i:06d}.png")
    lines = []
    for f in range(n):  # un piéton visible toute la séquence, occulté fortement aux frames 5-6
        x = 100 + 5 * f
        occ = 2 if f in (5, 6) else 0
        lines.append(f"{f} 3 Pedestrian 0 {occ} -1 {x} 150 {x + 40} 250 1.7 0.6 0.8 0 0 10 0")
        lines.append(f"{f} 4 Car 0 0 -1 600 200 800 300 1.5 1.6 4 0 0 20 0")
    lines.append("0 -1 DontCare -1 -1 -1 900 100 1000 200 -1 -1 -1 -1000 -1000 -1000 -10")
    (root / "label_02" / "0000.txt").write_text("\n".join(lines))


def test_split_is_12_4_5_disjoint_deterministic_and_id_only() -> None:
    s = compute_split()
    assert (len(s["train"]), len(s["validation"]), len(s["test"])) == (12, 4, 5)
    allids = s["train"] + s["validation"] + s["test"]
    assert sorted(allids) == SEQUENCE_IDS and len(set(allids)) == 21
    assert compute_split() == s
    assert split_manifest()["sha256"] == split_manifest()["sha256"]
    assert len(split_manifest()["dev_subset"]) == 2


def test_committed_split_file_matches_the_rule() -> None:
    import json
    from pathlib import Path

    f = Path(__file__).resolve().parents[2] / "configs" / "protocol" / "splits_v1.json"
    assert json.loads(f.read_text(encoding="utf-8")) == split_manifest()


def test_parse_audit_and_matching_on_fake_sequence(tmp_path) -> None:
    _fake_kitti(tmp_path)
    seq = load_sequence(tmp_path, "0000")
    a = audit(seq)
    assert a["n_pedestrian_tracks"] == 1 and a["n_pedestrian_boxes"] == 12
    assert a["eligible_tracks_h25_run5"] == 1 and a["dontcare_boxes"] == 1
    assert a["other_classes"] == {"Car": 12} and a["occlusion_level_counts"] == {0: 10, 2: 2}
    # détections : boîte GT décalée de 3 px (sauf frames 5-6 absentes), un faux positif ailleurs
    dets = []
    for f in range(12):
        fd = []
        if f not in (5, 6):
            x = 100 + 5 * f + 3
            fd.append(Detection(detection_id=f"d{f}a", frame_index=f, bbox_xyxy_px=(x, 150, x + 40, 250),
                                score=0.9, features=(0.9, 0.03, 0.27, 0.1, 0.5, 0.5, 0.5)))
        fd.append(Detection(detection_id=f"d{f}b", frame_index=f, bbox_xyxy_px=(500, 50, 540, 120),
                            score=0.4, features=(0.4, 0.03, 0.19, 0.4, 0.2, 0.5, 0.5)))
        dets.append(fd)
    scene = Scene(scene_id="0000", origin="kitti", width_px=1242, height_px=375,
                  timestamps_s=[i / 10 for i in range(12)], detections=dets)
    out = build_real_output(scene, seq)
    assert out.ground_truth.oracle_assoc[0]["d0a"] == 0 and out.ground_truth.oracle_assoc[0]["d0b"] == -1
    assert out.ground_truth.occluded[0][5] and not out.ground_truth.occluded[0][0]
    sd = from_real(out, ("score", "w_rel", "h_rel", "u_rel", "v_rel", "sharpness", "brightness"))
    assert sd.E.shape == (10, 2) and np.allclose(sd.E[:, 0], 3.0) and sd.excluded["false_positive"] == 12


def test_label_errors_are_explicit(tmp_path) -> None:
    (tmp_path / "bad.txt").write_text("0 1 Pedestrian 0 0")
    with pytest.raises(KittiError):
        parse_labels(tmp_path / "bad.txt")
    with pytest.raises(KittiError):
        load_sequence(tmp_path, "0099")


def test_evaluate_locked_runs_on_real_like_output(tmp_path) -> None:
    from adas_uncertainty.tracking.engine import TrackerParams, run_tracker
    from adas_uncertainty.tracking.providers import FixedR

    _fake_kitti(tmp_path, n=20)
    seq = load_sequence(tmp_path, "0000")
    dets = []
    for f in range(20):
        fd = []
        if f not in (5, 6):
            x = 100 + 5 * f + 2
            fd.append(Detection(detection_id=f"d{f}", frame_index=f, bbox_xyxy_px=(x, 150, x + 40, 250),
                                score=0.8, features=(0.8, 0.03, 0.27, 0.1, 0.5, 0.5, 0.5)))
        dets.append(fd)
    scene = Scene(scene_id="0000", origin="kitti", width_px=1242, height_px=375,
                  timestamps_s=[i / 10 for i in range(20)], detections=dets)
    out = build_real_output(scene, seq)
    rec = run_tracker(scene, FixedR(3.0), TrackerParams(), "locked", out.ground_truth.oracle_assoc)
    m = evaluate_locked(out, rec, 0.5)
    assert m["all"]["n_eligible_frames"] == 20 and m["degraded"]["n_eligible_frames"] == 2
    assert m["all"]["miss_rate"] == 0.0


def test_split_v2_committed_file_matches_rule_and_is_valid() -> None:
    import json
    from pathlib import Path

    from adas_uncertainty.data.kitti import split_manifest_v2

    f = Path(__file__).resolve().parents[2] / "configs" / "protocol" / "splits_v2.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    assert split_manifest_v2(m["eligible_counts"]) == m
    sp = m["split"]
    used = sp["train"] + sp["validation"] + sp["test"]
    assert len(used) == len(set(used)) == 15 and (len(sp["test"]), len(sp["validation"]), len(sp["train"])) == (5, 3, 7)
    assert all(m["eligible_counts"][i] > 0 for i in used)
