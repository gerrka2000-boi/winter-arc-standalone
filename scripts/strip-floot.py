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

# TEMPORARY SOURCE INSPECTION: locate the app's local data store and settings component.
for _file in (root / "public").rglob("*.js"):
    _src = _file.read_text(errors="ignore")
    _found = [(term, list(re.finditer(re.escape(term), _src))) for term in ("localStorage", "JSON.stringify", "Настройки", "completed", "notes", "habits")]
    if any(matches for _, matches in _found):
        print("APP SOURCE FILE", _file)
        for _term, _matches in _found:
            if _matches:
                print("APP SOURCE PROBE", _term, "matches", len(_matches))
                for _m in _matches[:2]:
                    print("APP SOURCE CONTEXT", _term, repr(_src[max(0, _m.start()-900):min(len(_src), _m.end()+1500)]))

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


# Offline calendar and swipe navigation.
tick = chr(96)
for p in (root / "public").rglob("_index-*.js"):
    s = p.read_text(errors="ignore")
    if "ТВОЙ ПУТЬ · ДЕНЬ ЗА ДНЁМ" in s: continue
    old = ",[T,E]=(0,r.useState)(" + tick*2 + "),D=(0,r.useRef)(null)"
    new = ",[T,E]=(0,r.useState)(" + tick*2 + "),[B,H]=(0,r.useState)(()=>new Date(new Date().getFullYear(),new Date().getMonth(),1)),[V,J]=(0,r.useState)(()=>{let d=new Date;return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}),[timerSeconds,setTimerSeconds]=(0,r.useState)(0),[timerRunning,setTimerRunning]=(0,r.useState)(false),Q=(0,r.useRef)(null),D=(0,r.useRef)(null)"
    if s.count(old)!=1: raise SystemExit("calendar state anchor mismatch "+str(p))
    s=s.replace(old,new)
    oldnav = "[[" + tick+"today"+tick+","+tick+"Сегодня"+tick+"],["+tick+"plan"+tick+","+tick+"План"+tick+"],["+tick+"training"+tick+","+tick+"Занятия"+tick+"],["+tick+"history"+tick+","+tick+"История"+tick+"],["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]"
    newnav = oldnav.replace(",["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]", ",["+tick+"calendar"+tick+","+tick+"Календарь"+tick+"],["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]")
    if s.count(oldnav)!=1: raise SystemExit("calendar nav anchor mismatch "+str(p))
    s=s.replace(oldnav,newnav)
    oldmain = "return(0,a.jsx)("+tick+"main"+tick+",{className:i.app,style:h?{backgroundImage:"+tick+"linear-gradient(rgba(247,247,244,.42), rgba(247,247,244,.52)), url("+"$"+"{h})"+tick+"}:void 0,children:"
    newmain = "return(0,a.jsx)("+tick+"main"+tick+",{className:i.app,style:{...(h?{backgroundImage:"+tick+"linear-gradient(rgba(247,247,244,.42), rgba(247,247,244,.52)), url("+"$"+"{h})"+tick+"}:{}),touchAction:'pan-y'},onTouchStart:e=>{Q.current=e.target.closest('input,textarea,button,select')?null:e.changedTouches[0].clientX},onTouchEnd:event=>{if(Q.current===null)return;let d=event.changedTouches[0].clientX-Q.current;Q.current=null;if(Math.abs(d)>75){let a=['today','plan','training','history','calendar','settings'],i=a.indexOf(e);t(a[Math.max(0,Math.min(5,i+(d<0?1:-1)))])}},children:"
    if s.count(oldmain)!=1: raise SystemExit("swipe anchor mismatch "+str(p))
    s=s.replace(oldmain,newmain)
    if s.count('k=s(),A=n.completed[k]||[]')!=1: raise SystemExit("selected date anchor mismatch "+str(p))
    s=s.replace('k=s(),A=n.completed[k]||[]','k=V,A=n.completed[k]||[]')
    timer_effect='},[C]);let M='
    if s.count(timer_effect)!=1: raise SystemExit("timer effect anchor mismatch "+str(p))
    s=s.replace(timer_effect,"},[C]);(0,r.useEffect)(()=>{if(!timerRunning)return;let id=window.setInterval(()=>setTimerSeconds(v=>v+1),1000);return()=>window.clearInterval(id)},[timerRunning]);let M=")
    old_today="(0,a.jsx)("+tick+"div"+tick+",{className:i.date,children:new Intl.DateTimeFormat("+tick+"ru-RU"+tick+",{day:"+tick+"numeric"+tick+",month:"+tick+"short"+tick+"}).format(new Date)})"
    new_today="(0,a.jsxs)("+tick+"div"+tick+",{style:{display:'flex',alignItems:'center',gap:5},children:[(0,a.jsx)("+tick+"button"+tick+",{className:i.outlineButton,onClick:()=>{let d=new Date(V+'T12:00:00');d.setDate(d.getDate()-1);J(Y(d))},children:'‹'}),(0,a.jsx)("+tick+"input"+tick+",{type:'date',value:V,onChange:e=>J(e.target.value),style:{maxWidth:132,minWidth:0,padding:'6px 4px',border:'1px solid #ddd',borderRadius:8,background:'transparent',fontSize:12}}),(0,a.jsx)("+tick+"button"+tick+",{className:i.outlineButton,onClick:()=>{let d=new Date(V+'T12:00:00');d.setDate(d.getDate()+1);J(Y(d))},children:'›'})]})"
    if s.count(old_today)!=1: raise SystemExit("today date header anchor mismatch "+str(p))
    s=s.replace(old_today,new_today)
    old_timer="(0,a.jsx)("+tick+"p"+tick+",{className:i.lead,children:"+tick+"Начальный объём намеренно небольшой. Между силовыми днями — восстановление, прогулка или мягкая подвижность."+tick+"}),n.workouts.map"
    new_timer="(0,a.jsx)("+tick+"p"+tick+",{className:i.lead,children:"+tick+"Начальный объём намеренно небольшой. Между силовыми днями — восстановление, прогулка или мягкая подвижность."+tick+"}),(0,a.jsxs)("+tick+"div"+tick+",{className:i.noteCard,children:[(0,a.jsx)("+tick+"strong"+tick+",{children:"+tick+"Таймер занятия"+tick+"}),(0,a.jsx)("+tick+"div"+tick+",{style:{fontSize:32,fontVariantNumeric:'tabular-nums',fontWeight:650,letterSpacing:1,margin:'8px 0'},children:String(Math.floor(timerSeconds/3600)).padStart(2,'0')+':'+String(Math.floor(timerSeconds/60)%60).padStart(2,'0')+':'+String(timerSeconds%60).padStart(2,'0')}),(0,a.jsxs)("+tick+"div"+tick+",{style:{display:'flex',gap:8},children:[(0,a.jsx)("+tick+"button"+tick+",{className:i.primaryButton,onClick:()=>setTimerRunning(v=>!v),children:timerRunning?"+tick+"Пауза"+tick+":"+tick+"Старт"+tick+"}),(0,a.jsx)("+tick+"button"+tick+",{className:i.outlineButton,onClick:()=>{setTimerRunning(false);setTimerSeconds(0)},children:"+tick+"Сброс"+tick+"})]})]}),n.workouts.map"
    if s.count(old_timer)!=1: raise SystemExit("training timer anchor mismatch "+str(p))
    s=s.replace(old_timer,new_timer)
    anchorview="e==="+tick+"history"+tick+"&&(0,a.jsxs)("+tick+"section"+tick+","
    view="""
e==='calendar'&&(0,a.jsxs)('section',{className:i.section,children:[
(0,a.jsx)('div',{className:i.eyebrow,children:'ТВОЙ ПУТЬ · ДЕНЬ ЗА ДНЁМ'}),(0,a.jsx)('h2',{children:'Календарь'}),
(0,a.jsxs)('div',{className:i.noteCard,children:[
(0,a.jsxs)('div',{style:{display:'flex',justifyContent:'space-between',alignItems:'center'},children:[
(0,a.jsx)('button',{className:i.outlineButton,onClick:()=>H(new Date(B.getFullYear(),B.getMonth()-1,1)),children:'‹'}),
(0,a.jsx)('strong',{children:new Intl.DateTimeFormat('ru-RU',{month:'long',year:'numeric'}).format(B)}),
(0,a.jsx)('button',{className:i.outlineButton,onClick:()=>H(new Date(B.getFullYear(),B.getMonth()+1,1)),children:'›'})]}),
(0,a.jsx)('div',{style:{display:'grid',gridTemplateColumns:'repeat(7,1fr)',gap:4},children:['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d=>(0,a.jsx)('span',{style:{textAlign:'center',fontSize:11},children:d},d))}),
(0,a.jsx)('div',{style:{display:'grid',gridTemplateColumns:'repeat(7,1fr)',gap:4},children:X.map(d=>(0,a.jsxs)('button',{onClick:()=>{J(d.key);if(!d.inMonth)H(new Date(d.date.getFullYear(),d.date.getMonth(),1))},style:{padding:5,minHeight:40,borderRadius:8,border:d.key===V?'2px solid #51446f':'1px solid #ddd',background:d.key===V?'#e9e3f2':d.count?'#dcebdd':'#fff',color:d.inMonth?'#28252c':'#999',display:'flex',flexDirection:'column',alignItems:'center'},children:[d.date.getDate(),(0,a.jsx)('span',{style:{width:5,height:5,borderRadius:9,background:d.count?'#527b58':d.note?'#8b70ad':'transparent'}})]},d.key))}),
(0,a.jsx)('button',{className:i.textButton,onClick:()=>{let d=new Date;H(new Date(d.getFullYear(),d.getMonth(),1));J(Y(d))},children:'Сегодня'})
]}),
(0,a.jsxs)('div',{className:i.noteCard,children:[
(0,a.jsx)('strong',{children:new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric'}).format(new Date(V+'T12:00:00'))}),
(n.completed[V]||[]).length?(0,a.jsx)('div',{className:i.historyList,children:n.habits.filter(h=>(n.completed[V]||[]).includes(h.id)).map(h=>(0,a.jsxs)('div',{children:[(0,a.jsx)('span',{children:h.title}),(0,a.jsx)('strong',{children:'✓'})]},h.id))}):(0,a.jsx)('p',{className:i.lead,children:'В этот день пока нет выполненных пунктов.'}),
n.notes[V]&&(0,a.jsx)('p',{style:{whiteSpace:'pre-wrap'},children:n.notes[V]})
]})]}),
"""
    if s.count(anchorview)!=1: raise SystemExit("calendar view anchor mismatch "+str(p))
    s=s.replace(anchorview,view+anchorview)
    dat="z=Object.entries(n.completed).filter(([,e])=>e.length).sort(([e],[t])=>t.localeCompare(e)).slice(0,30);return"
    rep="z=Object.entries(n.completed).filter(([,e])=>e.length).sort(([e],[t])=>t.localeCompare(e)).slice(0,30),Y=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'),X=Array.from({length:42},(_,i)=>{let f=new Date(B.getFullYear(),B.getMonth(),1),o=(f.getDay()+6)%7,date=new Date(B.getFullYear(),B.getMonth(),1-o+i),key=Y(date);return{date,key,inMonth:date.getMonth()===B.getMonth(),count:(n.completed[key]||[]).length,note:!!(n.notes[key]||'').trim()}});return"
    if s.count(dat)!=1: raise SystemExit("calendar data anchor mismatch "+str(p))
    s=s.replace(dat,rep)
    p.write_text(s)
    print("CALENDAR AND SWIPE INSTALLED:",p)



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
# Install the approved Winter Arc artwork as legacy and adaptive launcher icons.
icon_source = android / "app/src/main/res/drawable-nodpi/winter_arc_icon.jpg"
if not icon_source.exists() or icon_source.stat().st_size < 8_000 or not icon_source.read_bytes().startswith(bytes.fromhex("ffd8ff")):
    raise SystemExit("ERROR: repository launcher artwork is missing or invalid")
res_root = android / "app/src/main/res"
icon_dirs = [p for p in res_root.glob("mipmap-*") if p.is_dir() and p.name != "mipmap-anydpi-v26"]
if not icon_dirs:
    raise SystemExit("ERROR: Android mipmap resource folders not found")
for icon_dir in icon_dirs:
    for old_icon in (icon_dir / "ic_launcher.png", icon_dir / "ic_launcher_round.png"):
        if old_icon.exists(): old_icon.unlink()
    shutil.copyfile(icon_source, icon_dir / "ic_launcher.jpg")
    shutil.copyfile(icon_source, icon_dir / "ic_launcher_round.jpg")
adaptive = res_root / "mipmap-anydpi-v26"
if adaptive.exists():
    adaptive_xml = '''<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@android:color/black"/>\n    <foreground android:drawable="@drawable/winter_arc_icon"/>\n</adaptive-icon>\n'''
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
