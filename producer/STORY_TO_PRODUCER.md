# من قصة `story_brain` إلى فيديو كامل — للقنوات الـ14

`producer/empire_quality/src/empire_bridge.py` هو الجسر بين خط الأتمتة والـ producer:

```bash
# 1) تثبيت الخريطة: 14 قناة (7 عربية + 7 إنجليزية) داخل config/channels.json
python3 src/empire_bridge.py --sync

# 2) إنتاج قناة واحدة من قصة story_brain (بعد quality_gate.enforce)
python3 - <<'PY'
import json, sys
sys.path.insert(0, "src")
import empire_bridge as B, quality_gate as QG
from branding_manifest import MASTER_EMPIRE_CHANNELS as M
ch = next(c for c in M if c["slug"] == "ch4_malafat_serriya")
story = json.load(open("state/my_story.json"))            # مخرج story_brain
QG.enforce(story, ch)                                      # الهوك/البرهان/الطاقم
B.run_channels(["ch4_malafat_serriya"], {"ch4_malafat_serriya": story})
PY
```

## ما يضمنه الجسر
| مبدأ | كيف |
|---|---|
| لا نص مُختلق | كل مشهد = `dialogue` الأصلي من القصة حرفياً |
| تعدد أصوات | `cast_order` لكل قناة (4 أدوار) + `voice_role` من البوابة |
| بصمة مختلفة لكل قناة | سرعة/طبقة/مِكس (`warm_folk` / `cold_archive` / نسخ `_en`) + لوحة ألوان + ترتيب لقطات |
| التوأم الإنجليزي أصلي | صوت `en-US` + مِكس `_en` + ترتيب لقطات مختلف — وليس ترجمة صوتية للعربي |
| مجاني بالكامل | edge-tts + لقطات محلية + ffmpeg، بلا أي مفتاح |

## أرضية الجودة
الهوك المقاس على البوابة = **85** على 9/9 مواضيع عربية، و**82–90** للقنوات الإنجليزية.
لو القصة نفسها بلا حقيقة (سنة/رقم/مكان) تُعلن البوابة `needs_facts: true` بدل تلفيق رقم.
