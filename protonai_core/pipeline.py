# -*- coding: utf-8 -*-
"""
ProtonAI — المنسّق الوحيد (Pipeline)
INTAKE → QC → SEG → FEAT → STRAT → REVIEW → EXPORT
التشغيل:  python -m protonai_core.pipeline LUNG1-001
مع إقرار: python -m protonai_core.pipeline LUNG1-001 --ack
"""
from __future__ import annotations
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data_clean"
REPORTS = ROOT / "reports"
AUDIT = ROOT / "audit"

FEATURES_19 = [
    "volume_voxels", "tumor_slices", "max_slice_area",
    "mean_HU", "std_HU", "min_HU", "max_HU", "median_HU",
    "p10_HU", "p25_HU", "p75_HU", "p90_HU",
    "skewness", "kurtosis", "energy", "uniformity", "entropy",
    "iqr_HU", "range_HU",
]
USED_17 = [f for f in FEATURES_19 if f not in ("min_HU", "max_HU")]
MODES = ("features-only", "cached", "full")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# ---------------- المراحل ----------------
def stage_intake(pid: str):
    df = pd.read_csv(DATA / "protonai_final_dataset.csv")
    df["PatientID"] = df["PatientID"].astype(str).str.strip()
    row = df[df["PatientID"] == pid]
    if row.empty:
        return {"status": "STOP", "reason": f"patient {pid} not found"}
    return {"status": "OK", "reason": "", "row": row.iloc[0].to_dict()}


def stage_qc(row: dict):
    nan = [f for f in USED_17
           if row.get(f) is None or (isinstance(row.get(f), float) and np.isnan(row.get(f)))]
    ok = len(nan) == 0
    return {"status": "OK" if ok else "STOP",
            "reason": "" if ok else f"NaN in {nan}",
            "checks": [{"check": "no_nan_in_used_features", "pass": ok}]}


def stage_seg(mode: str):
    if mode == "features-only":
        return {"status": "SKIPPED",
                "reason": "features-only: using physician-defined mask features from dataset"}
    return {"status": "SKIPPED",
            "reason": f"mode '{mode}' needs masks/weights wiring (not connected yet)"}


def stage_feat(row: dict):
    return {"status": "OK",
            "features": {f: float(row[f]) for f in FEATURES_19},
            "used_features": USED_17}


def stage_strat(row: dict, feats: dict):
    scaler = joblib.load(ROOT / "scaler.pkl")
    pca = joblib.load(ROOT / "pca.pkl")
    clf = joblib.load(ROOT / "tumor_classifier.pkl")
    prof = pd.read_csv(DATA / "cluster_profile.csv")
    letter_map = dict(zip(prof["cluster_id"], prof["letter"]))

    X = np.array([[feats[f] for f in USED_17]], dtype=float)
    Xs = scaler.transform(X)
    cid = int(clf.predict(Xs)[0])

    conf = None
    if hasattr(clf, "decision_function"):
        d = np.asarray(clf.decision_function(Xs))[0]
        conf = float(abs(d)) if np.ndim(d) == 0 else float(np.sort(d)[-1] - np.sort(d)[-2])
    elif hasattr(clf, "predict_proba"):
        conf = float(np.max(clf.predict_proba(Xs)[0]))

    stored = int(row.get("tumor_group", -1))
    return {"status": "OK",
            "predicted_cluster": cid,
            "predicted_group": letter_map.get(cid, "?"),
            "stored_cluster": stored,
            "match": cid == stored,
            "confidence": conf,
            "pca": pca.transform(Xs)[0].tolist()}


def stage_review(strat: dict):
    if not strat.get("match", False):
        return {"status": "REVIEW", "reason": "predicted group != stored group"}
    if strat.get("confidence") is not None and strat["confidence"] < 0.1:
        return {"status": "REVIEW", "reason": "low confidence"}
    return {"status": "PROCEED", "reason": ""}


def stage_export(case: dict, ack: bool):
    if not ack:
        return {"status": "STOP",
                "reason": "human acknowledgment required (--ack)"}
    REPORTS.mkdir(parents=True, exist_ok=True)
    AUDIT.mkdir(parents=True, exist_ok=True)
    sha = _sha(case)
    path = REPORTS / f"case_{case['patient_id']}_{case['ts'].replace(':','')}.json"
    path.write_text(json.dumps(case, indent=2, ensure_ascii=False), encoding="utf-8")
    line = {"ts": case["ts"], "case": case["patient_id"], "mode": case["mode"],
            "decision": case["stages"]["review"]["status"],
            "report_sha256": sha, "actor": "pipeline"}
    with (AUDIT / "chain.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    return {"status": "OK", "report": str(path.relative_to(ROOT)), "sha256": sha}


# ---------------- المنسّق ----------------
def run_case(pid: str, mode: str = "features-only", ack: bool = False) -> dict:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    t0 = _now()
    case = {"patient_id": pid, "mode": mode, "ts": t0,
            "facts_snapshot": _load_json(ROOT / "facts.json").get("dataset", {}),
            "stages": {}}

    intake = stage_intake(pid); case["stages"]["intake"] = intake
    if intake["status"] == "STOP":
        case["decision"] = "STOP"; return case
    row = intake.pop("row")

    qc = stage_qc(row); case["stages"]["qc"] = qc
    if qc["status"] == "STOP":
        case["decision"] = "STOP"; return case

    case["stages"]["seg"] = stage_seg(mode)
    feat = stage_feat(row); case["stages"]["feat"] = feat
    strat = stage_strat(row, feat["features"]); case["stages"]["strat"] = strat
    review = stage_review(strat); case["stages"]["review"] = review
    case["decision"] = review["status"]

    case["stages"]["export"] = stage_export(case, ack)
    return case


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("patient_id")
    ap.add_argument("--mode", default="features-only", choices=MODES)
    ap.add_argument("--ack", action="store_true", help="human acknowledgment")
    a = ap.parse_args()
    print(json.dumps(run_case(a.patient_id, a.mode, a.ack), indent=2, ensure_ascii=False))
