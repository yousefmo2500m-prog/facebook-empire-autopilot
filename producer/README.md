# producer/empire_quality — مولّد الحلقات الكاملة (بدون مفاتيح، بدون تكلفة)

يكمّل `quality_gate.py` (الفحص) بمرحلة **إنتاج الفيديو الفعلي**: صوت درامي متعدد
الأصوات + لقطات متحركة + كابشن عربي RTL + مكس صوت.

## تشغيل
```bash
pip install edge-tts imageio-ffmpeg pillow numpy
# 1) الصوت (11 مشهد · 3 أصوات)
python3 -u src/produce.py ch6_daftar_rawi config/stories/CH06_arab_nom_6.json out/CH06.mp4
# 2) دقة أعلى (أبطأ — شغّله بـ nohup مع لوج ملف، لا داخل مهلة الأمر)
EQ_RES=720x1280 EQ_CRF=23 python3 -u src/produce.py ch7_aldalil_alakhir config/stories/CH07_aldalil_stardust.json out/CH07.mp4
```

## ما يفعله
1. `make_voice_track` — TTS لكل مشهد بصوت الدور من `config/channels.json` (edge-tts، مجاني)،
   ثم concat بفاصل 0.35s، ثم pitch/EQ/compress/loudnorm حسب مزاج القناة (`warm_folk` / `cold_archive`).
2. `build_timeline` — تقسيم الكابشن إلى لقطات 2.0–3.4s، كاميرات متبادلة، اهتزاز كشف.
3. `render_engine.render_timeline` — ليَرات من `assets/plates` بكاميرا متحركة + حبيبات/تدريج لوني،
   شريط القناة أعلى وكابشن RTL أسفل، ثم x264 + aac مع `alimiter=limit=0.891` (يمنع التقطيع عند 0.0dB).

## ملاحظات تشغيلية (أخطاء حقيقية صادفتنا)
- **لا تستخدم `stderr=subprocess.PIPE` مع ffmpeg في رندر طويل**: أنبوب 64KB يمتلئ فيتوقف
  ffmpeg للأبد ويبدو الرندر «شغّال» وهو ميت — الآن يُكتب اللوج إلى `<out>.fflog` ويُقرأ كملف.
- ffmpeg يكتب `moov` عند الخروج فقط → لا تحكم بالفشل من `moov atom not found` أثناء التشغيل؛
  راقب العملية أو انتظر سطر `[✓]`.
- `edge-tts` معامل `pitch` غير مستقر → استخدم `ffmpeg setrate/atempo` بدلًا منه.

## حُرّاس الرندر (اختبارات تمنع رجوع الأخطاء)
```bash
python3 tests/test_render_guards.py     # 3/3
```
1. `test_plates_are_distinct` — يمنع خطأ دمج «الحبيبات» الذي **استبدل كل اللقطات** بصورة واحدة.
2. `test_timeline_matches_audio` — مجموع مدد اللقطات = مدة الصوت ± 0.6s (كان فيه 18 ثانية انزياح كابشن).
3. `test_caption_split_never_breaks_words` — لا قطع كلمة عند تقسيم الكابشن.

## ملاحظات تشغيلية إضافية
- لا تستخدم `-shortest` مع أنبوب rawvideo: عند نهاية الصوت يقصّ الفيديو ويغلق الأنبوب
  فيظهر `BrokenPipeError` كأنه فشل، بينما الترميز نجح. الآن يُترك الترميز يكتمل ويُفحص `rc`.
