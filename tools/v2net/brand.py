#!/usr/bin/env python3
"""V2NET branding. Runs at build time, so upstream source stays untouched."""
import re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "junsoenaing19-lgtm/V2NET"
PKG = "com.v2net.vpn"
GREEN = "#FF39FF14"

def edit(path, old, new):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    if old not in s:
        print(f"::warning::{path}: '{old}' not found")
    p.write_text(s.replace(old, new), encoding="utf-8")

# Text shown to people
for base in ("app/src", "shared/src/commonMain/composeResources"):
    for p in (ROOT / base).rglob("strings.xml"):
        s = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r">([^<]*)<", lambda m: ">" + m[1].replace("ZedSecure", "V2NET") + "<", s), encoding="utf-8")

# Quoted text in Kotlin (class names are not touched)
def literal(m):
    t = m[0]
    if "PrivacyPolicy" in t:
        return t
    t = re.sub(r"CluvexStudio/ZedSecure(?![-\w])", REPO, t)
    return t.replace("ZedSecure", "V2NET")

for base in ("app/src/main/java", "shared/src"):
    for p in (ROOT / base).rglob("*.kt"):
        s = p.read_text(encoding="utf-8")
        n = re.sub(r'"(?:\\.|[^"\\\n])*"', literal, s)
        if n != s:
            p.write_text(n, encoding="utf-8")

# Own application ID
edit("app/build.gradle.kts", 'applicationId = "com.zedsecure.vpn"', f'applicationId = "{PKG}"')
edit("shared/src/commonMain/kotlin/dev/cluvex/zedsecure/data/update/UpdateChecker.kt", "com.zedsecure.vpn", PKG)

# Accent colour of the default theme
edit("shared/src/commonMain/kotlin/dev/cluvex/zedsecure/ui/bento/BentoPalette.kt", "0xFFC7F24E", "0xFF39FF14")

# Launcher icon
res = ROOT / "app/src/main/res"
shutil.copytree(ROOT / "tools/v2net/res", res, dirs_exist_ok=True)
(res / "drawable/ic_launcher_foreground.xml").unlink(missing_ok=True)

def vector(size, shapes):
    body = "".join(f'<path android:fillColor="{c}" android:pathData="{d}"/>' for c, d in shapes)
    return ('<vector xmlns:android="http://schemas.android.com/apk/res/android" '
            f'android:width="{size}dp" android:height="{size}dp" '
            f'android:viewportWidth="512" android:viewportHeight="512">{body}</vector>\n')

V = "M60,110 L170,110 L256,300 L342,110 L452,110 L290,440 L222,440 Z"
BOX = "M112,0 H400 A112,112 0 0 1 512,112 V400 A112,112 0 0 1 400,512 H112 A112,112 0 0 1 0,400 V112 A112,112 0 0 1 112,0 Z"

(res / "drawable/ic_launcher_background.xml").write_text(vector(108, [("#FF000000", "M0,0H512V512H0Z")]))
# Notification, tile and themed icons must be one flat colour
(res / "drawable/ic_tile_zed.xml").write_text(vector(24, [("#FFFFFFFF", V)]))
(res / "drawable/ic_launcher_monochrome.xml").write_text(vector(108, [("#FFFFFFFF",
    "M150,160 L212,160 L256,262 L300,160 L362,160 L274,360 L238,360 Z")]))

# Logo inside the app
draw = ROOT / "shared/src/commonMain/composeResources/drawable"
(draw / "ic_zed_mark.xml").write_text(vector(512, [(GREEN, BOX), ("#FF000000", V)]))
(draw / "ic_zed_glyph.xml").write_text(vector(24, [("#FFFFFFFF", V)]))
print("V2NET branding applied")
