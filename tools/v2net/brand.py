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
# Home screen: V2NET logo in place of the large Z
K = "shared/src/commonMain/kotlin/dev/cluvex/zedsecure"
shutil.copy(ROOT / "tools/v2net/logo/v2net_logo.png", draw / "v2net_logo.png")

def add_imports(path, names):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    lines = "".join(f"import {n}\n" for n in names if f"import {n}\n" not in s)
    p.write_text(s.replace("\nimport ", "\n" + lines + "import ", 1), encoding="utf-8")

Z = f"{K}/ui/glass/GlassZ.kt"
edit(Z, "fun GlassZControl(", "fun GlassZControlOriginal(")
add_imports(Z, ["androidx.compose.foundation.Image", "androidx.compose.foundation.clickable",
    "androidx.compose.foundation.layout.size", "org.jetbrains.compose.resources.painterResource",
    "dev.cluvex.zedsecure.shared.resources.Res", "dev.cluvex.zedsecure.shared.resources.v2net_logo"])
with (ROOT / Z).open("a", encoding="utf-8") as f:
    f.write("""
@Composable
fun GlassZControl(
    phase: GlassZPhase,
    onClick: () -> Unit,
    label: String,
    animate: Boolean,
    modifier: Modifier = Modifier,
    width: Dp = 176.dp,
) {
    Image(
        painterResource(Res.drawable.v2net_logo),
        contentDescription = label,
        alpha = when (phase) {
            GlassZPhase.Off -> 0.4f
            GlassZPhase.Busy -> 0.7f
            GlassZPhase.On -> 1f
        },
        modifier = modifier.size(width * 1.15f, width).clickable(role = Role.Button, onClick = onClick),
    )
}
""")

# Show IP addresses masked, e.g. 167.*.*.168
with (ROOT / f"{K}/ui/format/Format.kt").open("a", encoding="utf-8") as f:
    f.write("""
fun maskIp(ip: String?): String? = ip?.let {
    val sep = if (':' in it) ":" else "."
    val parts = it.split(sep).filter { p -> p.isNotEmpty() }
    if (parts.size < 3) it else "${parts.first()}$sep*$sep*$sep${parts.last()}"
}
""")

MASKS = {
    "ui/glass/GlassHome.kt": [("val ip = info.ipv4 ?: info.ipv6", "val ip = maskIp(info.ipv4 ?: info.ipv6)")],
    "ui/bento/BentoHome.kt": [("info.ipv4 ?: info.ipv6 else null", "maskIp(info.ipv4 ?: info.ipv6) else null")],
    "ui/noir/NoirHome.kt": [("info.ipv4 ?: info.ipv6 else null", "maskIp(info.ipv4 ?: info.ipv6) else null"),
        ("info.ipv4 ?: if (info.loading)", "maskIp(info.ipv4) ?: if (info.loading)"),
        ("NoirHomeFact(ipv6Label, it,", "NoirHomeFact(ipv6Label, maskIp(it)!!,")],
    "ui/home/PixelHome.kt": [("Text(ltrIsolate(it), maxLines = 1)", "Text(ltrIsolate(maskIp(it)!!), maxLines = 1)")],
    "ui/home/PixelDetails.kt": [("val shown = info.ipv4 ?: info.ipv6", "val shown = maskIp(info.ipv4 ?: info.ipv6)"),
        ("info.ipv6?.let { ltrIsolate(it) }", "info.ipv6?.let { ltrIsolate(maskIp(it)!!) }")],
    "ui/home/ConnectionInfoPill.kt": [("text = info.ipv4 ?:", "text = maskIp(info.ipv4) ?:"),
        ("info_ipv4), info.ipv4)", "info_ipv4), maskIp(info.ipv4))"),
        ("info.ipv6 ?: stringResource", "maskIp(info.ipv6) ?: stringResource")],
    "ui/map/GlassMap.kt": [('ltrIsolate(info.ipv4 ?: info.ipv6 ?: "—")', 'ltrIsolate(maskIp(info.ipv4 ?: info.ipv6) ?: "—")')],
    "ui/map/BentoMap.kt": [('value = info.ipv4 ?: info.ipv6 ?: "—"', 'value = maskIp(info.ipv4 ?: info.ipv6) ?: "—"')],
    "ui/map/IpDetailsPage.kt": [('ltrIsolate(ip ?: "—")', 'ltrIsolate(maskIp(ip) ?: "—")')],
    "ui/noir/NoirToolsMap.kt": [("info.ipv4 ?: info.ipv6, numeric", "maskIp(info.ipv4 ?: info.ipv6), numeric"),
        ('ltrIsolate(ip ?: "—")', 'ltrIsolate(maskIp(ip) ?: "—")')],
}
for name, pairs in MASKS.items():
    for old, new in pairs:
        edit(f"{K}/{name}", old, new)
    add_imports(f"{K}/{name}", ["dev.cluvex.zedsecure.ui.format.maskIp"])
# Every other Z mark becomes the logo
def use_logo(path):
    add_imports(path, ["androidx.compose.foundation.Image", "androidx.compose.foundation.layout.size",
        "androidx.compose.foundation.layout.fillMaxSize", "androidx.compose.ui.unit.dp", "androidx.compose.ui.unit.Dp",
        "org.jetbrains.compose.resources.painterResource",
        "dev.cluvex.zedsecure.shared.resources.Res", "dev.cluvex.zedsecure.shared.resources.v2net_logo"])

def sub(path, pattern, repl):
    p = ROOT / path
    s, n = re.subn(pattern, repl, p.read_text(encoding="utf-8"))
    if not n:
        print(f"::warning::{path}: pattern not found")
    p.write_text(s, encoding="utf-8")
    use_logo(path)

LOGO = "Image(painterResource(Res.drawable.v2net_logo), contentDescription = null, modifier = Modifier.{})"

# Shared Z mark: Noir and Glass settings, About, connect buttons
edit(Z, "fun GlassZMark(", "fun GlassZMarkOriginal(")
with (ROOT / Z).open("a", encoding="utf-8") as f:
    f.write("\n@Composable\nfun GlassZMark(color: Color, modifier: Modifier = Modifier) {\n    " + LOGO.replace("Modifier.{}", "modifier") + "\n}\n")

# Noir home badge
H = f"{K}/ui/noir/NoirHome.kt"
edit(H, "private fun HomeMarkBadge(", "private fun HomeMarkBadgeOriginal(")
with (ROOT / H).open("a", encoding="utf-8") as f:
    f.write("\n@Composable\nprivate fun HomeMarkBadge(size: Dp) {\n    " + LOGO.format("size(size)") + "\n}\n")
use_logo(H)

# Pixel home button, settings header, onboarding
sub(f"{K}/ui/home/HomeScreen.kt", r'else -> Text\(\s*text = "Z",(?s:.*?)softWrap = false,\s*\)', "else -> " + LOGO.format("fillMaxSize(0.8f)"))
sub(f"{K}/ui/settings/SettingsHero.kt", r'Icon\(\s*painterResource\(Res\.drawable\.ic_zed_glyph\),[^)]*\)[^)]*\)', LOGO.format("size(84.dp)"))
sub(f"{K}/ui/onboarding/Onboarding.kt", r'Icon\(painterResource\(Res\.drawable\.ic_zed_glyph\).*', LOGO.format("size(52.dp)"))
for name in ("ui/settings/AboutSheet.kt", "ui/noir/NoirToolsPages.kt"):
    sub(f"{K}/{name}", r"Res\.drawable\.ic_zed_mark\b", "Res.drawable.v2net_logo")

# Dark tile behind the logo
edit(f"{K}/ui/noir/NoirSettingsRoot.kt", "Modifier.size(52.dp).clip(NoirShapes.small()).background(c.accent)",
    "Modifier.size(52.dp).clip(NoirShapes.small()).background(androidx.compose.ui.graphics.Color.Black)")
for name in ("ui/settings/SettingsScreen.kt", "ui/settings/AboutSheet.kt"):
    for old in ("0xFFDDFB86", "0xFFC7F24E", "0xFFB6E23B"):
        sub(f"{K}/{name}", old, "0xFF0B140B")
# One sans-serif font everywhere (numbers keep the mono font)
T = ROOT / K / "ui/theme/Type.kt"
src, n = re.subn(r"fun (?!geistMono)(\w+Family)\(\) = FontFamily\(\s*Font\(.*?\n\)",
    r"fun \1(): FontFamily = FontFamily.SansSerif", T.read_text(encoding="utf-8"), flags=re.S)
if n < 8:
    print(f"::warning::Type.kt: only {n} fonts replaced")
T.write_text(src, encoding="utf-8")
# Hide the font picker
edit(f"{K}/ui/settings/SettingsScreen.kt", "if (!noirDesign) FontPicker(", "if (false) FontPicker(")
# Languages: keep only System and English
for name in ("ui/settings/SettingsScreen.kt", "ui/onboarding/Onboarding.kt"):
    p = ROOT / K / name
    src, n = re.subn(r'[ \t]*AppLanguage\.(?:Persian|Chinese|Russian|Spanish) to "[^"]*",\n', "", p.read_text(encoding="utf-8"))
    if n != 4:
        print(f"::warning::{name}: {n} languages removed")
    p.write_text(src, encoding="utf-8")
# Without these files, other phone languages fall back to English
for base in (ROOT / "app/src/main/res", ROOT / "shared/src/commonMain/composeResources"):
    for lang in ("fa", "zh", "ru", "es"):
        for d in base.glob(f"values-{lang}*"):
            shutil.rmtree(d)
# Home title
TITLE = '"V2NET - Fast Secure"'
BOLD = "fontWeight = androidx.compose.ui.text.font.FontWeight.Bold, fontFamily = androidx.compose.ui.text.font.FontFamily.SansSerif"
SIZE = "androidx.compose.ui.unit.TextUnit(20f, androidx.compose.ui.unit.TextUnitType.Sp)"

def title(path, pattern, repl):
    p = ROOT / K / path
    s, n = re.subn(pattern, repl, p.read_text(encoding="utf-8"))
    if n != 1:
        print(f"::warning::{path}: title matched {n} times")
    p.write_text(s, encoding="utf-8")

APP = r"stringResource\(Res\.string\.app_name\)"
title("ui/noir/NoirHome.kt", APP + r",(\s*)style = NoirType\.title\(20\.sp\),",
    TITLE + r",\1style = NoirType.title(18.sp).copy(" + BOLD + "),")
title("ui/bento/BentoHome.kt", r"title = " + APP, "title = " + TITLE)
title("ui/bento/BentoKit.kt", r"(Text\(\s*title,\s*)style = BentoType\.display\(\),",
    r'\1style = if (title.startsWith("V2NET")) BentoType.display().copy(fontSize = ' + SIZE + ", " + BOLD + ") else BentoType.display(),")
title("ui/home/HomeChrome.kt", r"text = " + APP + r",(\s*)style = MaterialTheme\.typography\.titleMediumEmphasized,",
    "text = " + TITLE + r",\1style = MaterialTheme.typography.titleMediumEmphasized.copy(" + BOLD + "),")
title("ui/home/HomeScreen.kt", r"text = " + APP + r",(\s*)style = MaterialTheme\.typography\.titleMedium,",
    "text = " + TITLE + r",\1style = MaterialTheme.typography.titleMedium,")

# Community: two Telegram links
A = f"{K}/ui/settings/AboutSheet.kt"
edit(A, 'TELEGRAM_URL = "https://t.me/CluvexStudio"', 'TELEGRAM_URL = "https://t.me/fast_mrvpn"')
edit(A, '"t.me/CluvexStudio",', '"t.me/fast_mrvpn",')
edit(A, 'GITHUB_URL = "https://github.com/CluvexStudio"', 'GITHUB_URL = "https://t.me/GYP5009"')
p = ROOT / A
src, n = re.subn(r'title = stringResource\(Res\.string\.about_github\),(\s*)subtitle = "github\.com/CluvexStudio",(\s*)art = SettingsArts\.GitHub,',
    r'title = "Telegram contact",\1subtitle = "t.me/GYP5009",\2art = SettingsArts.Telegram,', p.read_text(encoding="utf-8"))
if n != 1:
    print("::warning::AboutSheet.kt: second link not replaced")
p.write_text(src, encoding="utf-8")
print("V2NET branding applied")
