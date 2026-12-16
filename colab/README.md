# Wan 2.2 على Google Colab (بديل GPU مجاني)

## ليه نوتبوك يدوي؟
Google Colab المجاني **مفيهوش API رسمي للتشغيل التلقائي** — التشغيل بيحصل من المتصفح
بعد تسجيل دخول بحساب Google. فالنوتبوك ده «نقرة واحدة» مش أتمتة كاملة.
(لو كنا عايزين أتمتة كاملة من GitHub → كاجل هو الحل الوحيد المجاني، ومحتاج تحقّق موبايل.)

## الاستخدام

```bash
# 1) ابنِ النوتبوك بالإعدادات اللي عايزها
python colab/build_notebook.py \
  --prompt "A dusty stone chamber under an ancient temple, cinematic light, no people" \
  --vertical --duration 5
```

```bash
# 2) ارفع colab/wan22_colab.ipynb على https://colab.research.google.com
# 3) Runtime → Change runtime type → T4 GPU → Save
# 4) Runtime → Run all
# 5) الفيديو يطلع في /content/out.mp4 ومنسوخ لـ Google Drive/wan22
```

## الأمان
- `negative_prompt` فيه منع صريح للعري/الجنس + «no people, no person, no human, no face, no body».
- البرومبت لازم يكون للمكان/الشيء — ممنوع بطل/ملامح (قاعدة صاحب المشروع).
- `frames` دايمًا 4n+1 (17/49/81/113) — الموديل بيرفض أي عدد تاني.

## استلام النتيجة في النظام
 Colab مش بيوفر سحب أوتوماتيك، فالنتيجة بتتاخد يدويًا:
- إمّا تنزّلها من Colab/Drive وتحطّها في `output/`،
- وإمّا تبعت رابط Drive عام ونستخدم `gdown` في سكربت محلّي.
