"""Dostosowuje wygenerowany folder ios/ do gry ORIGAMI.

Uruchamiany automatycznie przez GitHub Actions po `flutter create --platforms=ios`.
Ustawia: identyfikator AdMob dla iPhone'a, zgodę na śledzenie (ATT), listę SKAdNetwork,
nazwę aplikacji, ukryty pasek statusu, czarny ekran startowy, zespół Apple do podpisu
i ikony iOS.
"""
import json
import pathlib
import plistlib
import re
import sys

TEAM_ID = "QSZS4P7LQB"  # zespół Apple Developer (Cube Mobile Games)

root = pathlib.Path(__file__).resolve().parent.parent
ios = root / "ios"


def fail(msg):
    print("BŁĄD PRZY DOSTOSOWANIU iOS: " + msg)
    sys.exit(1)


# ---------- konfiguracja ----------
cfg = json.loads((root / "config" / "reklamy.json").read_text(encoding="utf-8"))
ios_ads = cfg.get("ios")
if not isinstance(ios_ads, dict):
    fail("brak sekcji \"ios\" w config/reklamy.json")
app_id = ios_ads["admob_app_id"].strip()
if "~" not in app_id:
    fail("ios.admob_app_id w config/reklamy.json musi wyglądać jak ca-app-pub-XXXX~YYYY (z tyldą ~)")
if app_id == cfg.get("admob_app_id", "").strip():
    fail("identyfikator AdMob iOS nie może być taki sam jak na Androida")
pakiet = json.loads((root / "config" / "aplikacja.json").read_text(encoding="utf-8"))["pakiet"].strip()

# ---------- Info.plist ----------
# Lista sieci reklamowych SKAdNetwork zalecana przez Google AdMob
SKAN = """cstr6suwn9 4fzdc2evr5 2fnua5tdw4 ydx93a7ass p78axxw29g v72qych5uu ludvb6z3bs
cp8zw746q7 3sh42y64q3 c6k4g5qg8m s39g8k73mm 3qy4746246 hs6bdukanm mlmmfzh3r3 v4nxqhlyqp
wzmmz9fp6w su67r6k2v3 yclnxrl5pm 7ug5zh24hu gta9lk7p23 vutu7akeur y5ghdn5j9k v9wttpbfk9
n38lu8286q 47vhws6wlr kbd757ywx3 9t245vhmpl a2p9lx4jpn 22mmun2rn5 44jx6755aq k674qkevps
4468km3ulz 2u9pt9hc89 8s468mfl3y klf5c3l5u5 ppxm28t8ap kbmxgpxpgc uw77j35x4d 578prtvx9j
4dzt52r2t5 tl55sbb4fm c3frkrj4fj e5fvkxwrpn 8c4e2ghe7u 3rd42ekr43 97r2b46745 3qcr597p9d""".split()

plist_path = ios / "Runner" / "Info.plist"
if not plist_path.exists():
    fail("brak ios/Runner/Info.plist")
with open(plist_path, "rb") as f:
    p = plistlib.load(f)
p["GADApplicationIdentifier"] = app_id
p["SKAdNetworkItems"] = [{"SKAdNetworkIdentifier": s + ".skadnetwork"} for s in SKAN]
p["NSUserTrackingUsageDescription"] = (
    "Dzięki temu reklamy w grze mogą być lepiej dopasowane do Ciebie. "
    "/ This lets us show you more relevant ads.")
p["ITSAppUsesNonExemptEncryption"] = False
p["CFBundleDisplayName"] = "Origami"
p["UIStatusBarHidden"] = True
p["UIViewControllerBasedStatusBarAppearance"] = False
with open(plist_path, "wb") as f:
    plistlib.dump(p, f)

# ---------- podpis: zespół Apple tylko dla aplikacji (nie dla testów) ----------
pbx = ios / "Runner.xcodeproj" / "project.pbxproj"
t = pbx.read_text(encoding="utf-8")
t, n = re.subn(r"PRODUCT_BUNDLE_IDENTIFIER = " + re.escape(pakiet) + ";",
               "PRODUCT_BUNDLE_IDENTIFIER = " + pakiet + ";\n\t\t\t\tDEVELOPMENT_TEAM = " + TEAM_ID +
               ";\n\t\t\t\tCODE_SIGN_STYLE = Automatic;", t)
if n < 3:
    fail("nie znaleziono identyfikatora pakietu " + pakiet + " w project.pbxproj (znaleziono " + str(n) + ")")
t = re.sub(r"IPHONEOS_DEPLOYMENT_TARGET = (?:9|10|11|12)\.0;", "IPHONEOS_DEPLOYMENT_TARGET = 13.0;", t)
pbx.write_text(t, encoding="utf-8")

# ---------- czarny ekran startowy (potem intro CUBE MOBILE GAMES) ----------
for sb in ("LaunchScreen.storyboard", "Main.storyboard"):
    f = ios / "Runner" / "Base.lproj" / sb
    if f.exists():
        s = f.read_text(encoding="utf-8")
        s = re.sub(r'<color key="backgroundColor"[^>]*/>',
                   '<color key="backgroundColor" red="0" green="0" blue="0" alpha="1" '
                   'colorSpace="custom" customColorSpace="sRGB"/>', s)
        f.write_text(s, encoding="utf-8")

# ---------- minimalny iOS dla reklam Google ----------
podfile = ios / "Podfile"
if podfile.exists():
    s = podfile.read_text(encoding="utf-8")
    s = re.sub(r"^#?\s*platform :ios, '[0-9.]+'", "platform :ios, '13.0'", s, flags=re.M)
    podfile.write_text(s, encoding="utf-8")

# ---------- ikony iOS (bez przezroczystości – wymóg Apple) ----------
pub = root / "pubspec.yaml"
s = pub.read_text(encoding="utf-8")
s = s.replace("  android: true\n", "  android: false\n", 1)  # tu budujemy tylko iOS
if "  ios: false\n" in s:
    s = s.replace("  ios: false\n", "  ios: true\n  remove_alpha_ios: true\n", 1)
pub.write_text(s, encoding="utf-8")

print("iOS dostosowany. Pakiet: " + pakiet + ", AdMob App ID (iOS): " + app_id + ", zespół: " + TEAM_ID)
