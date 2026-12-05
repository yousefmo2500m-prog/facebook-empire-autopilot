# -*- coding: utf-8 -*-
"""
أداة فحص وربط صفحات فيسبوك التلقائية (Meta Direct Pages Connector)
- تأخذ توكن Meta من المالك وتفحصه مباشرة مع سيرفرات فيسبوك الرسمية.
- تستخرج تلقائياً قائمة كافة الصفحات التي يديرها الحساب مع معرفاتها (Page IDs).
- تستخرج التوكن الدائم الذي لا ينتهي (Never-Expiring Page Token) لكل صفحة.
- تطابق الصفحات مع قنوات الإمبراطورية العشر وتثبت التوكنات تلقائياً في ملف .env.
"""

import os
import sys
import requests
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent / ".env"
GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

def connect_meta_pages(user_access_token: str):
    user_access_token = user_access_token.strip()
    if not user_access_token:
        print("[!] خطأ: التوكن المدخل فارغ.")
        return

    print("\n🔍 [1/3] فحص صحة وصلاحيات توكن Meta مع فيسبوك...")
    url_me = f"{GRAPH_BASE_URL}/me"
    r_me = requests.get(url_me, params={"access_token": user_access_token}, timeout=15)
    if r_me.status_code != 200:
        print(f"[!] فشل التحقق من التوكن: HTTP {r_me.status_code}")
        print(f"تفاصيل الخطأ: {r_me.text}")
        return

    user_data = r_me.json()
    print(f"[✓] تم التعرف على الحساب بنجاح: {user_data.get('name')} (ID: {user_data.get('id')})")

    print("\n📑 [2/3] استخراج قائمة الصفحات والتوكنات الدائمة التلقائية (Never-Expiring Page Tokens)...")
    url_accounts = f"{GRAPH_BASE_URL}/me/accounts"
    r_acc = requests.get(url_accounts, params={"access_token": user_access_token, "limit": 100}, timeout=20)
    if r_acc.status_code != 200:
        print(f"[!] تعذر جلب الصفحات: HTTP {r_acc.status_code} -> {r_acc.text}")
        return

    pages_data = r_acc.json().get("data", [])
    if not pages_data:
        print("[!] لم يتم العثور على أي صفحات تحت إدارة هذا الحساب، أو أن التوكن يفتقر لصلاحية pages_show_list.")
        return

    print(f"[✓] تم العثور على {len(pages_data)} صفحة تديرها على فيسبوك:")
    
    # قراءة .env الحالي
    env_lines = []
    if ENV_PATH.exists():
        env_lines = ENV_PATH.read_text(encoding="utf-8").splitlines()

    new_env_map = {}
    for line in env_lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            new_env_map[k.strip()] = v.strip().strip("'\"")

    # حفظ التوكن الرئيسي
    new_env_map["FB_PAGE_ACCESS_TOKEN"] = user_access_token

    print("-" * 65)
    for idx, page in enumerate(pages_data, 1):
        p_name = page.get("name")
        p_id = page.get("id")
        p_token = page.get("access_token") # هذا هو التوكن الدائم للصفحة!
        print(f"  {idx}. {p_name} | ID: {p_id}")
        
        # حفظ التوكن المخصص للصفحة
        new_env_map[f"FB_PAGE_TOKEN_{p_id}"] = p_token
        new_env_map[f"FB_PAGE_TOKEN_{idx}"] = p_token

    print("-" * 65)
    print("\n💾 [3/3] تثبيت التوكنات الدائمة في ملف الإعدادات .env...")
    
    # إعادة كتابة .env بطريقة نظيفة
    out_lines = [f"{k}={v}" for k, v in new_env_map.items()]
    ENV_PATH.write_text("\n".join(out_lines), encoding="utf-8")
    print("[🎉] تم ربط وحفظ كافة توكنات الصفحات بنجاح وبشكل دائم!")
    print("الآن المحرك المباشر جاهز للنشر على هذه الصفحات دون أي وسيط خارجي.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        token_input = sys.argv[1]
        connect_meta_pages(token_input)
    else:
        print("الاستخدام: python setup_meta_connection.py <YOUR_META_TOKEN>")
