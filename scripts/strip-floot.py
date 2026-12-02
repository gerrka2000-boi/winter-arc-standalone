#!/usr/bin/env python3
from pathlib import Path
import re, shutil, xml.etree.ElementTree as ET

root = Path("extracted/android/app/src/main/assets")
tick = chr(96)
bundles = [
    root / "public/_assets/app-CVQaN7kl.js",
    root / "public/client/_assets/app-CVQaN7kl.js",
]
if not bundles[0].exists():
    raise SystemExit("ERROR: expected Winter Arc app bundle not found")

for bundle in bundles:
    if not bundle.exists():
        continue
    s = bundle.read_text()
    start = s.find(",l=" + tick + "https://floot.com" + tick)
    end = s.find("function de(e)", start)
    if start < 0 or end < 0:
        raise SystemExit(f"ERROR: auth block anchors missing in {bundle} (start={start}, end={end})")
    s = s[:start] + ";function de(e)" + s[end + len("function de(e)"):]
    native_guard = "window.location.protocol===" + tick + "capacitor:" + tick + "||window.location.hostname===" + tick + "localhost" + tick
    if s.count(native_guard) != 1:
        raise SystemExit(f"ERROR: expected one native Floot bridge guard in {bundle}, found {s.count(native_guard)}")
    guard_start = s.find(native_guard)
    bridge_end = s.find("window.requestIdleCallback||", guard_start)
    if bridge_end < 0:
        raise SystemExit(f"ERROR: native Floot bridge end anchor missing in {bundle}")
    # The preceding if-condition includes the Capacitor/localhost guard.
    # Keep the class setup, force that condition false, and excise the entire Floot bridge body.
    s = s[:guard_start] + "false){}" + s[bridge_end:]

    # Remove Floot's navigation guard (not needed by this local-only app).
    nav_start = s.find("(function(){var e=window,t=e.history;")
    nav_end = s.find(",(function(){if(typeof document>`u`", nav_start)
    if nav_start < 0 or nav_end < 0:
        raise SystemExit(f"ERROR: Floot navigation guard anchors missing in {bundle}")
    s = s[:nav_start] + s[nav_end + 1:]

    # Remove Floot's stylesheet-order and chunk-reload runtime.
    css_start = s.find(",(function(){let e=window.__FLOOT_CSS_ORDER__")
    css_end = s.find("var pd=document.getElementById(`root`)", css_start)
    if css_start < 0 or css_end < 0:
        raise SystemExit(f"ERROR: Floot CSS runtime anchors missing in {bundle}")
    s = s[:css_start] + ";" + s[css_end:]

    # Preserve the harmless route/head helpers without retaining Floot-owned names.
    s = s.replace("window.__flootHeadPageMounted", "window.__winterArcHeadPageMounted")
    s = s.replace("window.__flootPreloadRoute", "window.__winterArcPreloadRoute")
    s = s.replace("data-floot-head", "data-winter-arc-head")
    bundle.write_text(s)
    print("PATCHED BUNDLE:", bundle)

# Make a user-selected background visibly present instead of washing it out.
# The original 91-94% white overlay made photos almost invisible on mobile.
for base in (root / "public",):
    for p in base.rglob("*.js"):
        s = p.read_text(errors="ignore")
        old_gradient = "linear-gradient(rgba(247,247,244,.91), rgba(247,247,244,.94))"
        new_gradient = "linear-gradient(rgba(247,247,244,.42), rgba(247,247,244,.52))"
        if old_gradient in s:
            s = s.replace(old_gradient, new_gradient)
            p.write_text(s)
            print("IMPROVED BACKGROUND VISIBILITY:", p)

# Keep the generic Capacitor native bridge; remove Floot-only server/push assets.
server = root / "public/server"
if server.exists():
    shutil.rmtree(server)
for rel in ("public/floot-push-sw.js", "public/OneSignalSDKWorker.js"):
    p = root / rel
    if p.exists():
        p.unlink()
client_vite = root / "public/client/.vite"
if client_vite.exists():
    shutil.rmtree(client_vite)
    print("REMOVED obsolete client Vite SSR metadata")

# Strip Floot badge, remote favicon and analytics stubs from all shipped HTML variants.
for p in (root / "public/index.html", root / "public/client/index.html", root / "public/index_rendered.html"):
    if not p.exists():
        continue
    h = p.read_text()
    h = re.sub(r'<a[^>]*id="__Floot-madewithFloot"[^>]*>.*?</a>', '', h, flags=re.I|re.S)
    h = re.sub(r'<link[^>]*rel="icon"[^>]*>', '', h, flags=re.I)
    h = re.sub(r'window.flootAnalytics *= *\{.*?\}, *window.Tinybird *= *\{.*?\};?', '', h)
    h = re.sub(r'<script>window.__FLOOT_CSS_ORDER__=.*?</script>', '', h, flags=re.I|re.S)
    p.write_text(h)
    print("CLEANED HTML:", p)

# Change Android application identity away from Floot.
old = "app.floot.u27095146a1ce4ff689a0abf0e3dba707"
new = "com.gerrka.winterarc"
android = Path("extracted/android")
# Install the approved Winter Arc artwork as both legacy and adaptive launcher icons.
icon_source = android / "app/src/main/res/drawable-nodpi/winter_arc_icon.png"
if not icon_source.exists() or icon_source.stat().st_size < 100_000:
    raise SystemExit("ERROR: downloaded Winter Arc launcher artwork is missing or incomplete")
res_root = android / "app/src/main/res"
icon_dirs = [p for p in res_root.glob("mipmap-*") if p.is_dir() and p.name != "mipmap-anydpi-v26"]
if not icon_dirs:
    raise SystemExit("ERROR: Android mipmap resource folders not found")
for icon_dir in icon_dirs:
    shutil.copyfile(icon_source, icon_dir / "ic_launcher.png")
    shutil.copyfile(icon_source, icon_dir / "ic_launcher_round.png")
adaptive = res_root / "mipmap-anydpi-v26"
if adaptive.exists():
    adaptive.mkdir(parents=True, exist_ok=True)
    adaptive_xml = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@android:color/black"/>
    <foreground android:drawable="@drawable/winter_arc_icon"/>
</adaptive-icon>
'''
    (adaptive / "ic_launcher.xml").write_text(adaptive_xml)
    (adaptive / "ic_launcher_round.xml").write_text(adaptive_xml)
print("INSTALLED WINTER ARC LAUNCHER ICON in", len(icon_dirs), "density folders")
changed = []
for p in android.rglob("*"):
    if not p.is_file() or p.suffix.lower() not in {".gradle", ".kts", ".xml", ".json", ".java", ".kt", ".properties"}:
        continue
    try:
        t = p.read_text()
    except UnicodeDecodeError:
        continue
    if old in t:
        p.write_text(t.replace(old, new))
        changed.append(str(p))
print("PACKAGE ID replacements:", changed)

# Remove the Floot-only deep-link activity and its manifest registration.
manifest = android / "app/src/main/AndroidManifest.xml"
if manifest.exists():
    ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
    ET.register_namespace("tools", "http://schemas.android.com/tools")
    tree = ET.parse(manifest)
    manifest_root = tree.getroot()
    parents = {child: parent for parent in manifest_root.iter() for child in parent}
    targets = []
    for element in manifest_root.iter():
        if any("FlootLinkRouterActivity" in value for value in element.attrib.values()):
            current = element
            while current is not None and current.tag.split("}")[-1] not in {"activity", "activity-alias"}:
                current = parents.get(current)
            if current is not None and current not in targets:
                targets.append(current)
    for target in targets:
        parent = parents.get(target)
        if parent is not None:
            parent.remove(target)
    android_ns = "{http://schemas.android.com/apk/res/android}"
    tools_ns = "{http://schemas.android.com/tools}"
    for element in list(manifest_root):
        if element.tag.split("}")[-1] in {"uses-permission", "uses-permission-sdk-23"}:
            permission = element.attrib.get(android_ns + "name", "")
            if permission in {"android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"}:
                element.attrib[tools_ns + "node"] = "remove"
                print("BLOCKED merged permission:", permission)
    tree.write(manifest, encoding="utf-8", xml_declaration=True)
    if "FlootLinkRouterActivity" in manifest.read_text():
        raise SystemExit("ERROR: Floot link router remains in AndroidManifest.xml")
    print("REMOVED Floot manifest activity nodes:", len(targets))

java_root = android / "app/src/main/java"
old_pkg = java_root / "app/floot/u27095146a1ce4ff689a0abf0e3dba707"
main_activity = old_pkg / "MainActivity.java"
router_activity = old_pkg / "FlootLinkRouterActivity.java"
if router_activity.exists():
    router_activity.unlink()
new_pkg = java_root / "com/gerrka/winterarc"
new_pkg.mkdir(parents=True, exist_ok=True)
if main_activity.exists():
    shutil.move(str(main_activity), str(new_pkg / "MainActivity.java"))
main_file = new_pkg / "MainActivity.java"
if not main_file.exists():
    raise SystemExit("ERROR: MainActivity.java missing after package migration")
native_source = main_file.read_text()
native_source = native_source.replace("FLOOT_", "WINTER_ARC_")
native_source = native_source.replace("Floot", "WinterArc")
native_source = native_source.replace("floot", "winterArc")
if re.search("floot", native_source, re.I):
    raise SystemExit("ERROR: Floot identifier remains in native MainActivity")
main_file.write_text(native_source)
print("REBRANDED native system-bars plugin as WinterArcSystemBars; Android 15+ inset logic preserved")
if old_pkg.exists():
    for parent in (old_pkg, old_pkg.parent, old_pkg.parent.parent):
        try:
            parent.rmdir()
        except OSError:
            pass
print("REMOVED FlootLinkRouterActivity.java; moved MainActivity to", new_pkg)

# Temporary diagnostic: inspect the actual persisted state and view entry points.
for diagnostic_file in (root / "public").rglob("*.js"):
    diagnostic_text = diagnostic_file.read_text(errors="ignore")
    for diagnostic_marker in ("winter-arc-local-v1", "localStorage", "completed", "workouts", "habits", "createRoot"):
        diagnostic_index = diagnostic_text.find(diagnostic_marker)
        if diagnostic_index >= 0:
            print("APP MODEL DIAGNOSTIC", diagnostic_file, diagnostic_marker, diagnostic_text[max(0, diagnostic_index-700):diagnostic_index+1300])

# Report remaining integration markers for the audit.
needles = (
    "floot.com", "wint.floot.app", "native-exchange", "native-renew",
    "app-access-native", "This app is private", "FlootLinkRouterActivity",
    "__flootNativeAuth", "flootAnalytics", "OneSignal", "floot-push-sw",
    "__FLOOT_CSS_ORDER__", "__floot_chunk_reload_at", "[floot]",
    "__floot", "data-floot", "floot",
    "__FLOOT_CSS_ORDER__", "__floot_chunk_reload_at",
)
hits = []
for base in (root / "public", android / "app/src/main"):
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in {".js", ".mjs", ".html", ".json", ".xml", ".java", ".kt", ".gradle"}:
            continue
        try:
            t = p.read_text(errors="ignore")
        except Exception:
            continue
        for needle in needles:
            if needle.lower() in t.lower():
                hits.append((str(p), needle, t.lower().count(needle.lower())))
if hits:
    print("REMAINING MARKERS:")
    for hit in hits:
        print("  ", *hit)
    raise SystemExit("ERROR: Floot markers remain in packaged source tree")
else:
    print("REMAINING MARKERS: none")
