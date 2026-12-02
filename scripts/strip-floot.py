#!/usr/bin/env python3
from pathlib import Path
import re, json, shutil, sys

root = Path("extracted/android/app/src/main/assets")
bundles = [root / "public/_assets/app-CVQaN7kl.js", root / "public/client/_assets/app-CVQaN7kl.js"]
if not bundles[0].exists():
    raise SystemExit("ERROR: expected Winter Arc app bundle not found")
for bundle in bundles:
    if not bundle.exists():
        continue
    s = bundle.read_text()
tick = chr(96)
start = s.find(",l=" + tick + "https://floot.com" + tick)
end = s.find("function de(e)", start)
if start < 0 or end < 0:
    raise SystemExit(f"ERROR: auth block anchors missing (start={start}, end={end})")
s = s[:start] + ";function de(e)" + s[end + len("function de(e)"):]
native_guard = "window.location.protocol===" + tick + "capacitor:" + tick + "||window.location.hostname===" + tick + "localhost" + tick
if s.count(native_guard) != 1:
    raise SystemExit(f"ERROR: expected one native Floot bridge guard, found {s.count(native_guard)}")
s = s.replace(native_guard, "false", 1)
    bundle.write_text(s)
# Keep the generic Capacitor native bridge; remove Floot-only server/push assets.
server = root / "public/server"
if server.exists():
    shutil.rmtree(server)
for rel in ("public/floot-push-sw.js", "public/OneSignalSDKWorker.js"):
    p = root / rel
    if p.exists(): p.unlink()
# Strip the Floot badge and remote favicon from all shipped HTML variants.
for p in (root / "public/index.html", root / "public/client/index.html", root / "public/index_rendered.html"):
    if not p.exists(): continue
    h = p.read_text()
    h, n = re.subn(r'<a\b[^>]*id=["\']__Floot-madewithFloot["\'][\s\S]*?</a>', '', h, flags=re.I)
    h = re.sub(r'<link\b[^>]*rel=["\']icon["\'][^>]*>', '', h, flags=re.I)
    h = re.sub(r'window\.flootAnalytics\s*=\s*\{[^;]*\},\s*window\.Tinybird\s*=\s*\{[^;]*\};?', '', h)
    p.write_text(h)
# Change the Android package identifier in text configuration and source files.
old = "app.floot.u27095146a1ce4ff689a0abf0e3dba707"
new = "com.gerrka.winterarc"
android = Path("extracted/android")
changed = []
for p in android.rglob("*"):
    if not p.is_file() or p.suffix.lower() not in {".gradle", ".kts", ".xml", ".json", ".java", ".kt", ".properties"}:
        continue
    try: t = p.read_text()
    except UnicodeDecodeError: continue
    if old in t:
        p.write_text(t.replace(old, new)); changed.append(str(p))
print("SURGERY: native auth block removed")
print("SURGERY: Floot Capacitor fetch/URL bridge disabled")
print("SURGERY: Floot server and push workers removed")
print("SURGERY: Floot HTML badge, favicon and analytics stubs removed")
print("PACKAGE ID replacements:", changed)
# Report remaining Floot markers in shipped web assets and Android sources.
needles = ("floot.com", "wint.floot.app", "native-exchange", "native-renew",
           "app-access-native", "This app is private", "FlootLinkRouterActivity",
           "__flootNativeAuth", "flootAnalytics", "OneSignal", "floot-push-sw")
hits = []
for base in (root / "public", android / "app/src/main"):
    if not base.exists(): continue
    for p in base.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in {".js", ".mjs", ".html", ".json", ".xml", ".java", ".kt", ".gradle"}: continue
        try: t = p.read_text(errors="ignore")
        except Exception: continue
        for needle in needles:
            if needle.lower() in t.lower():
                hits.append((str(p), needle, t.lower().count(needle.lower())))
if hits:
    print("REMAINING MARKERS:")
    for h in hits: print("  ", *h)
else:
    print("REMAINING MARKERS: none")
