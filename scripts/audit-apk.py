#!/usr/bin/env python3
from pathlib import Path
from zipfile import ZipFile
import sys

apk = Path(sys.argv[1])
if not apk.is_file():
    raise SystemExit(f"ERROR: APK not found: {apk}")

forbidden = (
    "https://floot.com",
    "https://wint.floot.app",
    "native-exchange",
    "native-renew",
    "app-access-native",
    "This app is private",
    "__flootNativeAuth",
    "FlootLinkRouterActivity",
    "app.floot.u27095146a1ce4ff689a0abf0e3dba707",
    "floot-push-sw.js",
    "OneSignalSDKWorker.js",
    "window.flootAnalytics",
    "__Floot-madewithFloot",
    "__FLOOT_CSS_ORDER__",
    "__floot_chunk_reload_at",
    "[floot]",
    "__floot",
    "data-floot",
    "floot",
)
hits = []
with ZipFile(apk) as z:
    names = z.namelist()
    for name in names:
        if name.endswith((".js", ".mjs", ".html", ".json", ".xml", ".dex", ".so", ".txt")):
            data = z.read(name).decode("utf-8", "ignore").lower()
            for marker in forbidden:
                if marker.lower() in data:
                    hits.append((name, marker))
    for marker in ("assets/public/server/", "assets/public/floot-push-sw.js", "assets/public/OneSignalSDKWorker.js"):
        if any(name.startswith(marker) for name in names):
            hits.append(("<archive-entry>", marker))

if hits:
    print("FAIL: Floot integration markers remain in APK:")
    for name, marker in hits:
        print(f"  {name}: {marker}")
    raise SystemExit(1)

print(f"PASS: no Floot auth, endpoints, router, branding, analytics, server or push assets in {apk.name}")
print(f"APK size: {apk.stat().st_size} bytes")
