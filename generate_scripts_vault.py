# -*- coding: utf-8 -*-
"""
بنك ومخزون الاسكريبتات الفيروسية للقنوات العشر V1.0 (Viral Scripts Bank)
- يولد 3 موضوعات وسيناريوهات فيروسية لكل قناة من القنوات العشر (إجمالي 30 حلقة جاهزة).
- يفحص ويقيم كل هوك افتتاحي عبر محرك الـ 21 معادلة الفيروسية (youtube_intelligence).
- يحفظ الحلقات في: facebook-empire-autopilot/scripts_vault/
"""

import json
from pathlib import Path
from branding_manifest import MASTER_EMPIRE_CHANNELS
from story_brain import generate_reel_story

VAULT_DIR = Path(__file__).resolve().parent / "scripts_vault"
VAULT_DIR.mkdir(parents=True, exist_ok=True)

def generate_vault():
    print(f"🚀 Building Viral Scripts Vault for all {len(MASTER_EMPIRE_CHANNELS)} channels...")
    total_generated = 0
    
    for ch in MASTER_EMPIRE_CHANNELS:
        ch_id = ch["id"]
        ch_folder = VAULT_DIR / ch["folder"]
        ch_folder.mkdir(parents=True, exist_ok=True)
        print(f"\n[*] Generating 3 Viral Scripts for: {ch['name']} ({ch_id})...")
        
        channel_scripts = []
        for i in range(1, 4):
            story = generate_reel_story(ch, call_idx=i)
            filename = f"episode_{i:02d}_{story.get('hook_title', 'story')[:25].replace(' ', '_').replace(':', '')}.json"
            clean_file = ch_folder / filename
            clean_file.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
            
            h_audit = story.get("hook_audit", {})
            h_out = h_audit.get("raw_output", "")
            verdict = "Audited"
            for line in h_out.splitlines():
                if "VERDICT" in line or "score" in line:
                    verdict = line.strip()
                    break
            
            print(f"    [✓] Episode {i}: {story.get('hook_title')} | {verdict}")
            channel_scripts.append(story)
            total_generated += 1

    print(f"\n🎉 Successfully Generated {total_generated} Viral Scripts across all 10 Channels!")
    print(f"📁 Scripts Vault location: {VAULT_DIR}")

if __name__ == "__main__":
    generate_vault()
