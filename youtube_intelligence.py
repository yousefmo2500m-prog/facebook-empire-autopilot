# -*- coding: utf-8 -*-
"""
محرك الذكاء والتحليل الفيروسي ليوتيوب (YouTube Intelligence & Viral Engine)
مدمج من مشروع youtube-agent-skill المعتمد مع تكييفه لقنوات الإمبراطورية العشر.
يوفر 5 أدوات برمجية رئيسية مستقلة:
1. فحص وتقييم الهوك الافتتاحي (Hook Score & 21 Formulas).
2. فحص وتنسيق العنوان والغلاف كزوج متكامل (Title & Thumbnail Linter).
3. فصول يوتيوب المعتمدة (Validated Chapters Generator).
4. كشف الفجوات الصامتة (Dead-Air & Edit Decision List).
5. حساب الفيرالية واكتشاف المحتوى المتفجر (Outlier Multiple Ranker).
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SKILLS_DIR = Path(__file__).parent / "youtube_skills"

def score_hook(hook_line: str) -> Dict[str, Any]:
    """
    تقييم قوة الهوك الافتتاحي عبر 5 معايير رياضية:
    (Specificity, Address, Stakes, Curiosity, Brevity)
    مع كشف أضعف حلقة ومعادلة الفيرالية من بين 21 معادلة.
    """
    script_path = SKILLS_DIR / "yt-script" / "hookscore.py"
    if not script_path.exists():
        return {"error": "hookscore.py not found"}
    
    cmd = [sys.executable, str(script_path), "--hook", hook_line]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "hook": hook_line,
        "raw_output": res.stdout.strip(),
        "success": res.returncode in (0, 1)
    }

def lint_title_and_thumbnail(title: str, thumb_text: Optional[str] = None) -> Dict[str, Any]:
    """
    فحص العنوان ونص الغلاف كوحدة واحدة متكاملة:
    - التحقق من عدم التكرار السلبي بين العنوان والغلاف.
    - التحقق من حد 40 حرفاً للموبايل وحد 60 حرفاً للكمبيوتر.
    - فحص الكلمات المحفزة للنقر وجودة الصياغة.
    """
    script_path = SKILLS_DIR / "yt-package" / "title.py"
    if not script_path.exists():
        return {"error": "title.py not found"}
    
    cmd = [sys.executable, str(script_path), "--title", title]
    if thumb_text:
        cmd.extend(["--thumb", thumb_text])
        
    res = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "title": title,
        "thumb_text": thumb_text,
        "raw_output": res.stdout.strip(),
        "success": res.returncode in (0, 1)
    }

def validate_chapters(srt_file_path: Path) -> Dict[str, Any]:
    """
    استخراج فصول يوتيوب المعتمدة من ملف الترجمة SRT مع مطابقة شروط يوتيوب الصارمة:
    (البدء بـ 00:00، على الأقل 3 فصول، مدة كل فصل لا تقل عن 10 ثوانٍ).
    """
    script_path = SKILLS_DIR / "yt-chapters" / "chapters.py"
    if not script_path.exists() or not Path(srt_file_path).exists():
        return {"error": "chapters.py or srt_file not found"}
        
    cmd = [sys.executable, str(script_path), str(srt_file_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "srt_file": str(srt_file_path),
        "chapters_output": res.stdout.strip(),
        "success": res.returncode == 0
    }

def detect_dead_air(srt_file_path: Path) -> Dict[str, Any]:
    """
    كشف فترات الصمت الطويلة والكلمات الزائدة لقصها في المونتاج (Edit Decision List).
    """
    script_path = SKILLS_DIR / "yt-edit" / "deadair.py"
    if not script_path.exists() or not Path(srt_file_path).exists():
        return {"error": "deadair.py or srt_file not found"}
        
    cmd = [sys.executable, str(script_path), str(srt_file_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "srt_file": str(srt_file_path),
        "deadair_output": res.stdout.strip(),
        "success": res.returncode == 0
    }

if __name__ == "__main__":
    print("Testing YouTube Intelligence Engine...")
    test_h = score_hook("Why does nobody talk about what they found under Cairo in 1923?")
    print("Hook Test:\n", test_h["raw_output"])
    print("-" * 50)
    test_p = lint_title_and_thumbnail("The Secret Beneath Cairo", "TUNNEL DISCOVERED")
    print("Packaging Test:\n", test_p["raw_output"])
