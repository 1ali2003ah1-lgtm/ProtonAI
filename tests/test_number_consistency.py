# -*- coding: utf-8 -*-
"""🔒 حارس الأرقام: يمنع أي رقم بالوثائق يخالف facts.json."""
import json, re
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
FACTS = ROOT / "facts.json"
PUBLIC = ["README.md", "NUMBERS.md"]
ALL_DOCS = PUBLIC + ["CLAIMS.md", "LIMITATIONS.md", "INVENTORY.md"]


def _facts():
    if not FACTS.exists():
        pytest.skip("facts.json غير موجود بعد")
    return json.loads(FACTS.read_text(encoding="utf-8"))


def test_required_keys():
    f = _facts()
    for k in ("dataset", "groups", "clustering", "segmentation", "runtime"):
        assert k in f, f"facts.json ناقص مفتاح: {k}"
    assert f["dataset"]["features_extracted"] == 19
    assert f["dataset"]["features_used"] == 17


def test_groups_sum_to_patients():
    f = _facts()
    g = f["groups"]
    if any(g.get(k) is None for k in ("A", "B", "C")):
        pytest.skip("المجموعات لسه ما انقاست — شغّل repair_dataset.py")
    total = sum(g[k] for k in ("A", "B", "C"))
    assert total == f["dataset"]["n_patients"], \
        f"مجموع المجموعات {total} ≠ عدد المرضى {f['dataset']['n_patients']}"


def test_no_legacy_wrong_numbers():
    """422 و 9.4 أرقام خاطئة معروفة — ممنوعة بكل الوثائق."""
    bad = [(r"\b422\b", "الصحيح 421 (حسب scaler.pkl)"),
           (r"\b9\.4\s*(pts|patients|مريض)", "الصحيح 94 وليس 9.4")]
    hits = []
    for name in ALL_DOCS:
        p = ROOT / name
        if not p.exists(): continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith(("❌", ">", "|")) and "الصحيح" in line:
                continue  # سطر توثيقي يشرح الخطأ
            for pat, fix in bad:
                if re.search(pat, line):
                    hits.append(f"{name}:{i} → {fix}")
    assert not hits, "أرقام خاطئة:\n" + "\n".join(hits)


def test_patient_count_in_public_docs():
    f = _facts(); n = f["dataset"]["n_patients"]
    hits = []
    for name in PUBLIC:
        p = ROOT / name
        if not p.exists(): continue
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"(\d{3,4})\s*(patients?|مريض|مرضى)", txt, re.I):
            if int(m.group(1)) != n:
                hits.append(f"{name}: '{m.group(0)}' والمصدر يقول {n}")
    assert not hits, "تناقض عدد المرضى:\n" + "\n".join(hits)


def test_no_unmeasured_runtime_claim():
    f = _facts()
    if f["runtime"].get("measured"): return
    hits = []
    for name in PUBLIC:
        p = ROOT / name
        if not p.exists(): continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\b30\s*(sec|s|ثانية|ث)\b", line) or "99%" in line:
                hits.append(f"{name}:{i} → الزمن غير مقاس بعد")
    assert not hits, "ادعاء زمن غير مقاس:\n" + "\n".join(hits)
