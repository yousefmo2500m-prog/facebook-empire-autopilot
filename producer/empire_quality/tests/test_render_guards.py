# -*- coding: utf-8 -*-
"""
حُرّاس الرندر — تمنع رجوع نوعين من الأخطاء الفعلية التي ضربتنا:

 1) **استبدال اللقطات بقماشة واحدة**: خطأ في دمج «حبيبات الصورة» جعل كل لقطات الحلقة
    الصورة نفسها (ظهر في CH07: خمس لقطات مختلفة بنفس المنظر).
 2) **انزياح الكابشن**: مجموع مدد اللقطات يجب أن يساوي مدة الصوت ± 0.6s، وإلا الكابشن
    يتكلّم عن مشهد انتهى من زمن (CH06: 133.9s لقطات مقابل 115.9s صوت).

تشغيل:  python3 -m pytest tests/ -q   أو   python3 tests/test_render_guards.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import render_engine as RE  # noqa: E402
import produce as P  # noqa: E402


def test_plates_are_distinct():
    """كل لقطة يجب أن تكون صورة مختلفة فعلياً (لا قماشة موحّدة)."""
    RE._init_surface()
    names = ["train_night", "station", "guard", "corridor", "suitcase", "tickets"]
    plates = {}
    for n in names:
        a = RE.load_plate(n)
        plates[n] = a
        assert float(a.std()) > 25, f"اللقطة {n} مسطحة/تالفة (std={a.std():.1f})"
    # المقارنة بمتوسط فرق البكسل (لا بمتوسط السطوع: صورتان مختلفتان قد يتساويان في السطوع)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = float(np.abs(plates[names[i]] - plates[names[j]]).mean())
            assert d > 12.0, (
                f"اللقطتان {names[i]} و{names[j]} متطابقتان تقريباً (فرق {d:.1f}) — "
                "خطأ استبدال اللقطات بالقماشة رجع")


def test_timeline_matches_audio():
    """مجموع اللقطات = مدة الصوت (لا انزياح كابشن)، ولا لقطة > 3.5s."""
    cfg = json.loads((ROOT / "config" / "channels.json").read_text(encoding="utf-8"))
    ch = cfg["channels"]["ch6_daftar_rawi"]
    story = {"scenes": [
        {"speaker": "narrator", "vo": "القفال عاش خمسة وخمسين سنة بعديها. ومات في البيت.", "chunk": 3},
        {"speaker": "elder", "vo": "فتحنا الشنطة قدام المحقق ولقينا سبع تذاكر.", "chunk": 3},
        {"speaker": "hero", "vo": "بابا… تذاكر أغلى من الركاب ليه؟", "chunk": 3},
    ]}
    durs = [13.0, 7.5, 4.2]
    shots, total = P.build_timeline(ch, story, durs)
    expected = sum(max(1.6, d + 0.35) for d in durs)
    assert abs(total - expected) < 0.6, f"انزياح: لقطات {total:.1f}s مقابل صوت {expected:.1f}s"
    assert all(s["dur"] <= 3.5 for s in shots), "فيه لقطة أطول من 3.5s (دستور G5)"
    assert len({s["cap"] for s in shots}) == len(shots), "كابشن مكرر"


def test_caption_split_never_breaks_words():
    """التقسيم لا يقطع كلمة ولا يُنتج خانة فاضية."""
    txt = "القطر مشي. ووقفنا في محطة طويلة. العربية رقم ستة كانت مقفولة من جوّه."
    for n in (1, 2, 3, 4, 5):
        parts = P.split_captions(txt, n)
        assert all(p.strip() for p in parts)
        joined = " ".join(parts).split()
        assert joined == txt.split(), f"كلمات ضاعت عند التقسيم إلى {n}"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"✓ {fn.__name__}")
    print(f"\n{len(fns)}/{len(fns)} حُرّاس ناجحون")
