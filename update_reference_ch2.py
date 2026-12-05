from pathlib import Path

ref_file = Path('/home/user/facebook-empire-autopilot/المراجع_الرسمية_المعتمدة.md')
if ref_file.exists():
    text = ref_file.read_text(encoding='utf-8')
    # Update Lina Basyouni text to correct Mohy Basyouni / In A Minute
    old_row = '| **2 & 7** | **«بَـيـن الـعَـوالِـم»** | **«Between Worlds»** | أبعاد موازية، عوالم الجن، ورعب كوني ملحمي ما وراء الطبيعة | [لينا بسيوني (Lina Basyouni)](https://www.facebook.com/lina.basyouni.3) |'
    new_row = '| **2 & 7** | **«بَـيـن الـعَـوالِـم»** | **«Between Worlds»** | وثائقي الغموض والمفارقات والحقائق الصادمة (مدرسة وثائقي في دقيقة) | [محيي بسيوني / وثائقي في دقيقة (Mohy Basyouni)](https://www.facebook.com/lina.basyouni.3) |'
    if old_row in text:
        text = text.replace(old_row, new_row)
        ref_file.write_text(text, encoding='utf-8')
        print("Updated reference markdown successfully!")
    else:
        print("Row pattern not directly matched, checking contents...")
