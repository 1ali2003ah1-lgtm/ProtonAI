#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ProtonAI — Dataset Repair & Verification  (Day 1·4)

المشكلة: protonai_final_dataset.csv هيدر 30 عمود لكن صفوف الذيل 20 حقل.
الحل: إعادة البناء من الأصول السليمة + قياس مؤشرات حقيقية.

المخرجات في data_clean/:
  protonai_final_dataset.csv   (421 × 30 نظيف)
  patient_groups.csv           (المجموعة + الثقة + PCA)
  cluster_profile.csv          (حجم كل مجموعة ووسيط الحجم)
  verification_report.json     (أرقام آلية)
  VERIFICATION.md              (تقرير_readable)
  facts_patch.json             (يُدمج في facts.json)

التشغيل:
  python repair_dataset.py
  python repair_dataset.py --clinical-csv NSCLC_clinical.csv
"""
import argparse, json, re, sys, warnings
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import silhouette_score

FEATURES_19 = [
    "volume_voxels", "tumor_slices", "max_slice_area",
    "mean_HU", "std_HU", "min_HU", "max_HU", "median_HU",
    "p10_HU", "p25_HU", "p75_HU", "p90_HU",
    "skewness", "kurtosis", "energy", "uniformity", "entropy",
    "iqr_HU", "range_HU",
]
CLINICAL_8 = ["age", "clinical_T_Stage", "Clinical.N.Stage", "Clinical.M.Stage",
              "gender", "Histology", "Survival.time", "deadstatus.event"]
PROTOCOLS = {"A": "Focused High-Dose Proton Beam",
             "B": "Wide-Field High-Dose Proton Beam",
             "C": "Standard Proton Beam Protocol"}
FALLBACK_17 = [f for f in FEATURES_19 if f not in ("min_HU", "max_HU")]


def log(m=""): print(m, flush=True)
def head(t): log("\n" + "=" * 66 + f"\n{t}\n" + "=" * 66)


def load_radiomics(root):
    p = root / "advanced_radiomics_421.csv"
    if not p.exists(): sys.exit(f"[ERROR] مفقود: {p}")
    df = pd.read_csv(p)
    miss = [c for c in FEATURES_19 + ["PatientID"] if c not in df.columns]
    if miss: sys.exit(f"[ERROR] أعمدة ناقصة: {miss}")
    df["PatientID"] = df["PatientID"].astype(str).str.strip()
    d = int(df["PatientID"].duplicated().sum())
    if d:
        log(f"[WARN] {d} معرّف مكرر → الإبقاء على الأول")
        df = df.drop_duplicates("PatientID", keep="first")
    log(f"[OK] الخصائص: {len(df)} مريض × {len(FEATURES_19)} خاصية")
    return df.reset_index(drop=True)


def recover_clinical(root):
    p = root / "protonai_final_dataset.csv"
    stats = {"exists": p.exists(), "rows_30": 0, "rows_20": 0, "rows_other": 0}
    if not p.exists():
        log("[WARN] الملف التالف غير موجود — ماكو استرجاع")
        return pd.DataFrame(columns=["PatientID"] + CLINICAL_8), stats
    rows, widths = [], Counter()
    with p.open("r", encoding="utf-8", errors="replace") as fh:
        header = fh.readline().rstrip("\n").split(",")
        idx = {n: i for i, n in enumerate(header)}
        for line in fh:
            parts = line.rstrip("\n").split(",")
            widths[len(parts)] += 1
            if len(parts) != len(header): continue
            pid = parts[idx["PatientID"]].strip() if "PatientID" in idx else ""
            if not pid: continue
            r = {"PatientID": pid}
            for c in CLINICAL_8:
                r[c] = parts[idx[c]] if c in idx else np.nan
            rows.append(r)
    stats["rows_30"] = widths.get(30, 0)
    stats["rows_20"] = widths.get(20, 0)
    stats["rows_other"] = sum(v for k, v in widths.items() if k not in (20, 30))
    log(f"[OK] صفوف الملف التالف: 30-حقل={stats['rows_30']} | 20-حقل={stats['rows_20']} | أخرى={stats['rows_other']}")
    return pd.DataFrame(rows), stats


def load_external(path):
    df = pd.read_csv(path)
    pid = next((c for c in df.columns
                if c.lower().replace("_", "") in ("patientid", "patient", "id")), None)
    if pid is None: sys.exit("[ERROR] الملف السريري بلا عمود PatientID")
    df = df.rename(columns={pid: "PatientID"})
    df["PatientID"] = df["PatientID"].astype(str).str.strip()
    keep = ["PatientID"] + [c for c in CLINICAL_8 if c in df.columns]
    log(f"[OK] سريري خارجي: {len(df)} صف · {len(keep)-1}/8 أعمدة")
    return df[keep].drop_duplicates("PatientID", keep="first")


def load_artifacts(root, n):
    for name in ("scaler.pkl", "pca.pkl", "tumor_classifier.pkl"):
        if not (root / name).exists(): sys.exit(f"[ERROR] مفقود: {root/name}")
    scaler = joblib.load(root / "scaler.pkl")
    pca = joblib.load(root / "pca.pkl")
    clf = joblib.load(root / "tumor_classifier.pkl")
    names = getattr(scaler, "feature_names_in_", None)
    feats = list(names) if names is not None else list(FALLBACK_17)
    log(f"[OK] الأدوات: sklearn={sklearn.__version__} · النموذج يتوقع {len(feats)} خاصية")
    if len(feats) == 17:
        log("     → 19 مستخرجة / 17 مستخدمة (min_HU و max_HU مستبعدتان)")
    seen = getattr(scaler, "n_samples_seen_", None)
    if seen is not None:
        log(f"[{'OK' if int(seen)==n else 'WARN'}] الـ scaler مُدرَّب على {int(seen)} · الداتا {n}")
    return scaler, pca, clf, feats


def predict(rad, scaler, pca, clf, feats):
    miss = [c for c in feats if c not in rad.columns]
    if miss: sys.exit(f"[ERROR] خصائص ناقصة: {miss}")
    X = rad[feats].to_numpy(dtype=float)
    bad = int((~np.isfinite(X)).sum())
    if bad:
        log(f"[WARN] {bad} قيمة غير منتهية → تعويض بوسيط العمود")
        med = np.nanmedian(np.where(np.isfinite(X), X, np.nan), axis=0)
        for j in range(X.shape[1]):
            m = ~np.isfinite(X[:, j]); X[m, j] = med[j]
    Xs = scaler.transform(X)
    labels = np.asarray(clf.predict(Xs)).astype(int)
    conf = np.full(len(labels), np.nan)
    if hasattr(clf, "decision_function"):
        d = np.asarray(clf.decision_function(Xs))
        conf = np.abs(d) if d.ndim == 1 else d.max(1) - np.sort(d, 1)[:, -2]
    elif hasattr(clf, "predict_proba"):
        conf = np.asarray(clf.predict_proba(Xs)).max(1)
    coords = pca.transform(Xs) if getattr(pca, "n_components_", 2) >= 2 else None
    sil = float(silhouette_score(Xs, labels)) if len(set(labels)) > 1 else None
    log(f"[OK] التنبؤ: {len(labels)} مريض · مجموعات={sorted(set(labels))} · silhouette={sil}")
    return labels, conf, coords, sil


def build_mapping(rad, labels):
    rows = []
    for cid in sorted(set(labels)):
        m = labels == cid
        rows.append({"cluster_id": int(cid), "n": int(m.sum()),
                     "median_volume_voxels": float(np.median(rad.loc[m, "volume_voxels"])),
                     "mean_volume_voxels": float(np.mean(rad.loc[m, "volume_voxels"])),
                     "median_tumor_slices": float(np.median(rad.loc[m, "tumor_slices"]))})
    ordered = sorted(rows, key=lambda r: r["median_volume_voxels"])
    if len(ordered) == 3:
        ordered = [ordered[0], ordered[-1], ordered[1]]   # A أصغر · B أكبر · C وسط
    letters = ["A", "B", "C"] if len(ordered) == 3 else [chr(65+i) for i in range(len(ordered))]
    mapping = {}
    for L, r in zip(letters, ordered):
        r.update(letter=L, protocol=PROTOCOLS.get(L, "Unassigned"))
        mapping[r["cluster_id"]] = r
    return mapping, rows


def bootstrap_stability(Xs, labels, n_iter=100, seed=42):
    """ثبات التجميع: إعادة تشغيل K-means ببذور مختلفة ومقارنة التسميات."""
    try:
        from sklearn.cluster import KMeans
        from sklearn.metrics import adjusted_rand_score
        k = len(set(labels)); rng = np.random.RandomState(seed); scores = []
        for i in range(n_iter):
            km = KMeans(n_clusters=k, n_init=10, random_state=int(rng.randint(1e6))).fit(Xs)
            scores.append(adjusted_rand_score(labels, km.labels_))
        return float(np.mean(scores)), float(np.std(scores))
    except Exception as e:
        log(f"[WARN] تعذّر حساب الثبات: {e}")
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--clinical-csv", default=None)
    ap.add_argument("--out", default="data_clean")
    ap.add_argument("--no-bootstrap", action="store_true")
    a = ap.parse_args()
    root, out = Path(a.root).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    head("ProtonAI — إصلاح الداتا والتحقق")
    rad = load_radiomics(root)
    rec, stats = recover_clinical(root)
    if a.clinical_csv:
        clin = load_external(Path(a.clinical_csv)); src = f"ملف خارجي: {a.clinical_csv}"
    else:
        clin = rec; src = f"مسترجع من الملف التالف ({len(rec)} صف سليم)"

    scaler, pca, clf, feats = load_artifacts(root, len(rad))
    labels, conf, coords, sil = predict(rad, scaler, pca, clf, feats)
    mapping, profile = build_mapping(rad, labels)

    Xs = scaler.transform(rad[feats].to_numpy(dtype=float))
    stab, stab_sd = (None, None) if a.no_bootstrap else bootstrap_stability(Xs, labels)

    df = rad[FEATURES_19 + ["PatientID"]].copy()
    df["tumor_group"] = labels
    df = df.merge(clin, on="PatientID", how="left")
    for c in CLINICAL_8:
        if c not in df.columns: df[c] = np.nan
    df["recommended_protocol"] = [mapping[int(g)]["protocol"] for g in labels]
    df = df[FEATURES_19 + ["PatientID", "tumor_group"] + CLINICAL_8 + ["recommended_protocol"]]
    df.to_csv(out / "protonai_final_dataset.csv", index=False)

    side = pd.DataFrame({"PatientID": rad["PatientID"], "cluster_id": labels,
                         "group_letter": [mapping[int(g)]["letter"] for g in labels],
                         "confidence": conf})
    if coords is not None: side["pca_1"], side["pca_2"] = coords[:, 0], coords[:, 1]
    side.to_csv(out / "patient_groups.csv", index=False)
    pd.DataFrame(profile).to_csv(out / "cluster_profile.csv", index=False)

    counts = {v["letter"]: v["n"] for v in mapping.values()}
    n_surv = int(pd.to_numeric(df["Survival.time"], errors="coerce").notna().sum())
    rep = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sklearn": sklearn.__version__,
        "n_patients": int(len(df)), "n_columns": int(len(df.columns)),
        "features_extracted": 19, "features_used": len(feats),
        "silhouette": round(sil, 4) if sil is not None else None,
        "bootstrap_stability_ari_mean": round(stab, 4) if stab is not None else None,
        "bootstrap_stability_ari_std": round(stab_sd, 4) if stab_sd is not None else None,
        "groups": counts, "mapping": list(mapping.values()),
        "raw_file_integrity": stats, "clinical_source": src,
        "n_with_survival": n_surv,
        "malformed_rows_fixed": stats["rows_20"] + stats["rows_other"],
    }
    (out / "verification_report.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "facts_patch.json").write_text(json.dumps({
        "dataset": {"n_patients": rep["n_patients"], "features_extracted": 19, "features_used": len(feats)},
        "groups": counts,
        "clustering": {"algorithm": "K-means", "silhouette": rep["silhouette"],
                       "bootstrap_stability": rep["bootstrap_stability_ari_mean"]},
        "survival": {"n_with_followup": n_surv}
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    md = ["# VERIFICATION — تقرير الداتا", f"*{rep['generated_utc']}*", "",
          f"- المرضى: **{rep['n_patients']}** · الأعمدة: **{rep['n_columns']}**",
          f"- صفوف تالفة أُصلحت: **{rep['malformed_rows_fixed']}**",
          f"- خصائص: **19 مستخرجة / {len(feats)} مستخدمة**",
          f"- Silhouette: **{rep['silhouette']}**",
          f"- ثبات التجميع (ARI): **{rep['bootstrap_stability_ari_mean']}**",
          f"- مرضى عندهم بيانات بقاء: **{n_surv}**", "",
          "| المجموعة | cluster | العدد | وسيط الحجم | البروتوكول |", "|---|---|---|---|---|"]
    for m in sorted(mapping.values(), key=lambda r: r["letter"]):
        md.append(f"| {m['letter']} | {m['cluster_id']} | {m['n']} | {m['median_volume_voxels']:.0f} | {m['protocol']} |")
    (out / "VERIFICATION.md").write_text("\n".join(md), encoding="utf-8")

    head("النتيجة")
    log(f"المرضى: {len(df)} · الأعمدة: {len(df.columns)} · صفوف أُصلحت: {rep['malformed_rows_fixed']}")
    log(f"Silhouette: {rep['silhouette']} · ثبات ARI: {rep['bootstrap_stability_ari_mean']}")
    for m in sorted(mapping.values(), key=lambda r: r["letter"]):
        log(f"  {m['letter']}  n={m['n']:<4} median_vol={m['median_volume_voxels']:>9.0f}  {m['protocol']}")
    log(f"\nبيانات البقاء متوفرة لـ {n_surv} مريض")
    log(f"\n📁 {out}")
    log("الخطوة الجاية: راجع VERIFICATION.md ثم ادمج facts_patch.json في facts.json")


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=UserWarning)
    main()
