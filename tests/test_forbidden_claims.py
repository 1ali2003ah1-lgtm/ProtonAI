# -*- coding: utf-8 -*-
"""🔒 حارس الادعاءات: يمنع عودة الادعاءات التي انرفضت بالمناقشة."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["README.md", "NUMBERS.md", "CLAIMS.md", "LIMITATIONS.md"]

CANONICAL = [
    "لا يشخّص، لا يكتشف الورم، لا يحدّد الجرعة، ولا يعالج",
    "no diagnosis, no dose prescription",
]
FORBIDDEN = [
    (r"يشخ\s*[ّ]?\s*ص", "النظام لا يشخّص"),
    (r"يكتشف\s+(الورم|السرطان)", "النظام لا يكتشف الورم"),
    (r"يحدد\s+الورم\s+من", "الورم يحدده الطبيب"),
    (r"يحدد\s+الجرعة", "الجرعة يحددها الطبيب"),
    (r"أفضل\s+من\s+الأنظمة\s+التجارية", "ماكو مقارنة منشورة"),
    (r"أول\s+(بالعالم|في\s+العالم)", "ادعاء أسبقية غير موثّق"),
    (r"\bdiagnos(e|es|ing)\b", "no diagnosis"),
    (r"\bdetect(s|ing)?\s+(the\s+)?(tumor|cancer)\b", "no tumor detection"),
    (r"\bworld'?s?\s+(best|first|strongest)\b", "unsubstantiated claim"),
    (r"\bbeats?\s+(commercial|competitors)\b", "no head-to-head study"),
]
EXEMPT = ("❌", "⛔", "NOT-A-CLAIM:", "ممنوع", "الصحيح", "لا يشخّص", "does not diagnose")


def test_no_forbidden_claims():
    hits = []
    for name in DOCS:
        p = ROOT / name
        if not p.exists(): continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if any(x in line for x in EXEMPT): continue
            probe = line
            for c in CANONICAL: probe = probe.replace(c, "")
            for pat, why in FORBIDDEN:
                if re.search(pat, probe, re.I):
                    hits.append(f"{name}:{i} → {why}\n   {line.strip()[:110]}")
    assert not hits, "ادعاءات ممنوعة:\n" + "\n".join(hits)


def test_positioning_present():
    p = ROOT / "README.md"
    if not p.exists(): return
    txt = p.read_text(encoding="utf-8")
    assert ("لا يشخّص" in txt) or ("no diagnosis" in txt.lower()), \
        "README لازم يحتوي جملة التموضع والحدود"
