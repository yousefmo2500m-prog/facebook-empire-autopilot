import re
from pathlib import Path

renderer_p = Path('/home/user/facebook-empire-autopilot/cinema_renderer.py')
code = renderer_p.read_text(encoding='utf-8')

# 1. Update scale/crop filter with Hollywood Color Grade
old_vf = 'vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,unsharp=5:5:0.8:5:5:0.0"'
new_vf = 'vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.12:brightness=-0.02:saturation=1.22"'
if old_vf in code:
    code = code.replace(old_vf, new_vf)
    print("Updated visual filter to Hollywood Color Grade!")

# 2. Update CRF and faststart in final encode
code = code.replace('-crf", "20"', '-crf", "26", "-movflags", "+faststart"')

renderer_p.write_text(code, encoding='utf-8')
print("cinema_renderer.py upgraded successfully!")
