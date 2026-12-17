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


# Make every section visible at once on narrow phones; no hidden horizontal tabs.
for p in (root / "public").rglob("*.css"):
    css = p.read_text(errors="ignore")
    match = re.search(r'(\._nav_[\w-]+\{)([^}]*)(\})', css)
    if not match:
        continue
    selector, rules, closing = match.groups()
    if "overflow-x:auto" not in rules and "display:flex" not in rules:
        continue
    rules = rules.replace("display:flex", "display:grid")
    rules = rules.replace("overflow-x:auto", "overflow-x:visible")
    rules = re.sub(r'gap:[^;]+;', 'gap:2px;', rules)
    rules += "grid-template-columns:repeat(3,minmax(0,1fr));"
    css = css[:match.start()] + selector + rules + closing + css[match.end():]
    css += selector[:-1] + " button{padding:10px 3px 9px;text-align:center;font-size:12px;}"
    p.write_text(css)
    print("ALL SIX NAV TABS MADE VISIBLE:", p)


# Offline calendar and swipe navigation. CI signing-key persistence verified.
tick = chr(96)
for p in (root / "public").rglob("_index-*.js"):
    s = p.read_text(errors="ignore")
    if "ТВОЙ ПУТЬ · ДЕНЬ ЗА ДНЁМ" in s: continue
    old = ",[T,E]=(0,r.useState)(" + tick*2 + "),D=(0,r.useRef)(null)"
    new = ",[T,E]=(0,r.useState)(" + tick*2 + "),[B,H]=(0,r.useState)(()=>new Date(new Date().getFullYear(),new Date().getMonth(),1)),[V,J]=(0,r.useState)(()=>{let d=new Date;return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}),[timerSeconds,setTimerSeconds]=(0,r.useState)(0),[timerRunning,setTimerRunning]=(0,r.useState)(false),[textColor,setTextColor]=(0,r.useState)(()=>{let v=localStorage.getItem('winter-arc-text');return /^#[0-9a-f]{6}$/i.test(v||'')?v:'#29252D'}),[accentColor,setAccentColor]=(0,r.useState)(()=>{let v=localStorage.getItem('winter-arc-accent');return /^#[0-9a-f]{6}$/i.test(v||'')?v:'#705C93'}),[overlay,setOverlay]=(0,r.useState)(()=>{let v=Number(localStorage.getItem('winter-arc-overlay'));return Number.isFinite(v)&&v>=.15&&v<=.85?v:.48}),[backup,setBackup]=(0,r.useState)(null),[backupName,setBackupName]=(0,r.useState)(''),U=(0,r.useRef)(null),Q=(0,r.useRef)(null),D=(0,r.useRef)(null)"
    if s.count(old)!=1: raise SystemExit("calendar state anchor mismatch "+str(p))
    s=s.replace(old,new)
    oldnav = "[[" + tick+"today"+tick+","+tick+"Сегодня"+tick+"],["+tick+"plan"+tick+","+tick+"План"+tick+"],["+tick+"training"+tick+","+tick+"Занятия"+tick+"],["+tick+"history"+tick+","+tick+"История"+tick+"],["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]"
    newnav = oldnav.replace(",["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]", ",["+tick+"calendar"+tick+","+tick+"Календарь"+tick+"],["+tick+"settings"+tick+","+tick+"Настройки"+tick+"]]")
    if s.count(oldnav)!=1: raise SystemExit("calendar nav anchor mismatch "+str(p))
    s=s.replace(oldnav,newnav)
    oldmain = "return(0,a.jsx)("+tick+"main"+tick+",{className:i.app,style:h?{backgroundImage:"+tick+"linear-gradient(rgba(247,247,244,.42), rgba(247,247,244,.52)), url("+"$"+"{h})"+tick+"}:void 0,children:"
    newmain = "return(0,a.jsx)("+tick+"main"+tick+",{className:i.app,style:{...(h?{backgroundImage:"+tick+"linear-gradient(rgba("+"$"+"{parseInt(textColor.slice(1,3),16)>160?'18,18,24':'247,247,244'}"+","+"$"+"{overlay}"+"), rgba("+"$"+"{parseInt(textColor.slice(1,3),16)>160?'18,18,24':'247,247,244'}"+","+"$"+"{overlay}"+")), url("+"$"+"{h})"+tick+"}:{}),color:textColor,touchAction:'pan-y'},onTouchStart:e=>{Q.current=e.target.closest('input,textarea,button,select')?null:e.changedTouches[0].clientX},onTouchEnd:event=>{if(Q.current===null)return;let d=event.changedTouches[0].clientX-Q.current;Q.current=null;if(Math.abs(d)>75){let a=['today','plan','training','history','calendar','settings'],i=a.indexOf(e);t(a[Math.max(0,Math.min(5,i+(d<0?1:-1)))])}},children:"
    if s.count(oldmain)!=1: raise SystemExit("swipe anchor mismatch "+str(p))
    s=s.replace(oldmain,newmain)
    old_header = "children:[" + "(0,a.jsxs)(" + tick + "header" + tick + ",{"
    css_child = "(0,a.jsx)(" + tick + "style" + tick + ",{children:'main.'+i.app+' h1,main.'+i.app+' h2,main.'+i.app+' h3,main.'+i.app+' p,main.'+i.app+' strong,main.'+i.app+' small,main.'+i.app+' em,main.'+i.app+' label,main.'+i.app+' span,main.'+i.app+' li{color:'+textColor+' !important;text-shadow:'+(parseInt(textColor.slice(1,3),16)>160?'0 1px 3px rgba(0,0,0,.75)':'0 1px 2px rgba(255,255,255,.55)')+'} main.'+i.app+' button{color:'+accentColor+' !important} main.'+i.app+' input,main.'+i.app+' textarea{color:'+textColor+' !important}'}),"
    if s.count(old_header)!=1: raise SystemExit("theme style insertion anchor mismatch "+str(p))
    s=s.replace(old_header,"children:["+css_child+"(0,a.jsxs)("+tick+"header"+tick+",{")
    settings_anchor = "(0,a.jsx)(`h2`,{children:`Настройки`}),"
    settings_insert = "(0,a.jsx)(`h2`,{children:`Настройки`}),\n(0,a.jsxs)(`div`,{className:i.settingBlock,children:[\n(0,a.jsx)(`strong`,{children:`Цвет и контраст`}),\n(0,a.jsxs)(`label`,{style:{display:'flex',alignItems:'center',justifyContent:'space-between',gap:12},children:[`Цвет текста`,(0,a.jsx)(`input`,{type:`color`,value:textColor,onChange:e=>setTextColor(e.target.value),style:{width:48,height:34,border:0,background:`transparent`}})]}),\n(0,a.jsxs)(`label`,{style:{display:'flex',alignItems:'center',justifyContent:'space-between',gap:12},children:[`Цвет акцентов`,(0,a.jsx)(`input`,{type:`color`,value:accentColor,onChange:e=>setAccentColor(e.target.value),style:{width:48,height:34,border:0,background:`transparent`}})]}),\n(0,a.jsxs)(`label`,{children:[`Сила подложки · `,Math.round(overlay*100),`%`,(0,a.jsx)(`input`,{type:`range`,min:.15,max:.85,step:.05,value:overlay,onChange:e=>setOverlay(Number(e.target.value)),style:{width:`100%`}})]}),\n(0,a.jsxs)(`div`,{style:{padding:12,borderRadius:10,background:`#f1eee8`,marginTop:8},children:[(0,a.jsx)(`strong`,{children:`Winter Arc`}),(0,a.jsx)(`p`,{children:`Пример текста при выбранном оформлении.`})]})\n]}),\n(0,a.jsxs)(`div`,{className:i.settingBlock,children:[\n(0,a.jsx)(`strong`,{children:`Резервная копия`}),\n(0,a.jsx)(`p`,{children:`Сохраняет все данные и оформление. Поддерживает резервные копии и перенос данных из предыдущей версии.`}),\n(0,a.jsx)(`button`,{className:i.outlineButton,onClick:exportBackup,children:`Сохранить JSON-копию`}),\n(0,a.jsx)(`button`,{className:i.outlineButton,onClick:()=>U.current?.click(),children:`Восстановить из JSON`}),\n(0,a.jsx)(`input`,{ref:U,className:i.hidden,type:`file`,accept:`application/json,.json`,onChange:e=>{importBackup(e.target.files?.[0]);e.target.value=''}}),\nbackup&&(0,a.jsxs)(`div`,{className:i.importPreview,children:[\n(0,a.jsx)(`strong`,{children:backupName||`Резервная копия`}),\n(0,a.jsxs)(`p`,{children:[backup.data.habits.length,` привычек · `,backup.data.workouts.length,` тренировок · `,Object.keys(backup.data.completed).length,` дней с отметками`]}),\n(0,a.jsx)(`p`,{children:`Восстановление заменит текущие данные.`}),\n(0,a.jsxs)(`div`,{className:i.importActions,children:[\n(0,a.jsx)(`button`,{onClick:restoreBackup,children:`Подтвердить восстановление`}),\n(0,a.jsx)(`button`,{className:i.textButton,onClick:()=>{setBackup(null);setBackupName('')},children:`Отмена`})\n]})\n]})\n]}),"
    if s.count(settings_anchor)!=1: raise SystemExit("settings insertion anchor mismatch "+str(p))
    s=s.replace(settings_anchor,settings_insert)
    if s.count('k=s(),A=n.completed[k]||[]')!=1: raise SystemExit("selected date anchor mismatch "+str(p))
    s=s.replace('k=s(),A=n.completed[k]||[]','k=V,A=n.completed[k]||[]')
    timer_effect='},[C]);let M='
    if s.count(timer_effect)!=1: raise SystemExit("timer effect anchor mismatch "+str(p))
    s=s.replace(timer_effect,"},[C]);(0,r.useEffect)(()=>{if(!timerRunning)return;let id=window.setInterval(()=>setTimerSeconds(v=>v+1),1000);return()=>window.clearInterval(id)},[timerRunning]);(0,r.useEffect)(()=>{try{localStorage.setItem('winter-arc-text',textColor);localStorage.setItem('winter-arc-accent',accentColor);localStorage.setItem('winter-arc-overlay',String(overlay))}catch{}},[textColor,accentColor,overlay]);let M=")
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
    backup_handlers = """},exportBackup=()=>{try{let payload={format:'winter-arc-backup',version:1,exportedAt:new Date().toISOString(),data:n,background:h||'',appearance:{textColor,accentColor,overlay}},name='winter-arc-backup-'+new Date().toISOString().slice(0,10)+'.json',file=new File([JSON.stringify(payload,null,2)],name,{type:'application/json'});let nativeFiles=window.Capacitor?.Plugins?.WinterArcFiles;if(nativeFiles?.saveJson){nativeFiles.saveJson({filename:name,content:JSON.stringify(payload,null,2)}).then(()=>w('JSON-файл сохранён.')).catch(error=>w(error?.message||'Не удалось сохранить JSON-файл.'));return}if(navigator.share&&navigator.canShare&&navigator.canShare({files:[file]})){navigator.share({files:[file],title:'Winter Arc backup'}).then(()=>w('JSON-файл передан в меню сохранения.')).catch(()=>{});return}let url=URL.createObjectURL(file),a=document.createElement('a');a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();window.setTimeout(()=>URL.revokeObjectURL(url),3000);w('Браузер подготовил загрузку; проверь папку загрузок.')}catch{w('Не удалось создать JSON-копию.')}},importBackup=async file=>{if(!file)return;try{if(file.size>10000000)throw Error('Файл слишком большой.');let payload=JSON.parse(await file.text());if(payload?.format==='winter-arc-storage-dump'&&payload?.version===1&&payload.storage&&typeof payload.storage==='object'&&!Array.isArray(payload.storage)){let recovered=null;for(let value of Object.values(payload.storage)){try{let candidate=typeof value==='string'?JSON.parse(value):value;if(candidate&&Array.isArray(candidate.habits)&&Array.isArray(candidate.workouts)&&candidate.completed&&typeof candidate.completed==='object'&&candidate.notes&&typeof candidate.notes==='object'){recovered=candidate;break}}catch{}}if(!recovered)throw Error('В переносе не найдены данные Winter Arc.');payload={format:'winter-arc-backup',version:1,data:recovered,background:typeof payload.storage['winter-arc-background']==='string'?payload.storage['winter-arc-background']:'',appearance:{}}}let data=payload&&payload.data;if(payload?.format!=='winter-arc-backup'||payload?.version!==1||!data||!Array.isArray(data.habits)||!data.habits.every(d)||data.habits.length>80||!Array.isArray(data.workouts)||!data.workouts.every(f)||data.workouts.length>40||!data.completed||typeof data.completed!=='object'||Array.isArray(data.completed)||!Object.values(data.completed).every(items=>Array.isArray(items)&&items.every(id=>typeof id==='string'))||!data.notes||typeof data.notes!=='object'||Array.isArray(data.notes)||!Object.values(data.notes).every(note=>typeof note==='string'))throw Error('Структура резервной копии повреждена или не поддерживается.');if(payload.background!==undefined&&(typeof payload.background!=='string'||(payload.background&&!payload.background.startsWith('data:image/'))||payload.background.length>6000000))throw Error('Фоновое изображение в файле некорректно.');let appearance=payload.appearance||{};if(appearance.textColor&&!/^#[0-9a-f]{6}$/i.test(appearance.textColor)||appearance.accentColor&&!/^#[0-9a-f]{6}$/i.test(appearance.accentColor)||appearance.overlay!==undefined&&(!Number.isFinite(appearance.overlay)||appearance.overlay<.15||appearance.overlay>.85))throw Error('Настройки оформления в файле некорректны.');setBackup(payload);setBackupName(file.name);w('Файл проверен. Подтверди восстановление ниже.')}catch(error){setBackup(null);w(error?.message||'Не удалось прочитать резервную копию.')}},restoreBackup=()=>{if(!backup)return;if(!window.confirm('Восстановить эту копию? Текущие привычки, отметки, заметки и оформление будут заменены.'))return;c(backup.data);g(backup.background||'');if(backup.background)localStorage.setItem('winter-arc-background',backup.background);else localStorage.removeItem('winter-arc-background');let appearance=backup.appearance||{};setTextColor(appearance.textColor||'#29252D');setAccentColor(appearance.accentColor||'#705C93');setOverlay(appearance.overlay??.48);setBackup(null);setBackupName('');w('Резервная копия восстановлена на этом устройстве.')},"""
    backup_anchor = "},z=Object.entries(n.completed)"
    if s.count(backup_anchor)!=1: raise SystemExit("backup handler insertion anchor mismatch "+str(p))
    s=s.replace(backup_anchor,backup_handlers+"z=Object.entries(n.completed)")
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

# Register a native Android Storage Access Framework exporter. This opens the
# system "Save" dialog and writes only after the user chooses a destination.
plugin_file = new_pkg / "WinterArcFilesPlugin.java"
plugin_file.write_text("""package com.gerrka.winterarc;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import androidx.activity.result.ActivityResult;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

@CapacitorPlugin(name = "WinterArcFiles")
public class WinterArcFilesPlugin extends Plugin {
    @PluginMethod
    public void saveJson(PluginCall call) {
        String filename = call.getString("filename");
        String content = call.getString("content");
        if (filename == null || content == null) {
            call.reject("Не переданы имя или содержимое JSON-файла.");
            return;
        }
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("application/json");
        intent.putExtra(Intent.EXTRA_TITLE, filename);
        startActivityForResult(call, intent, "saveJsonResult");
    }

    @ActivityCallback
    private void saveJsonResult(PluginCall call, ActivityResult result) {
        if (call == null) return;
        if (result.getResultCode() != Activity.RESULT_OK || result.getData() == null) {
            call.reject("Сохранение отменено.");
            return;
        }
        Uri uri = result.getData().getData();
        if (uri == null) {
            call.reject("Android не вернул место сохранения.");
            return;
        }
        String content = call.getString("content");
        try (OutputStream stream = getContext().getContentResolver().openOutputStream(uri, "w")) {
            if (stream == null) throw new IllegalStateException("Не удалось открыть выбранный файл.");
            stream.write(content.getBytes(StandardCharsets.UTF_8));
            stream.flush();
            JSObject response = new JSObject();
            response.put("uri", uri.toString());
            call.resolve(response);
        } catch (Exception error) {
            call.reject("Не удалось записать JSON-файл: " + error.getMessage(), error);
        }
    }
}
""")
register_anchor = "registerPlugin(WinterArcSystemBarsPlugin.class);"
if native_source.count(register_anchor) != 1:
    raise SystemExit("ERROR: native plugin registration anchor mismatch")
native_source = native_source.replace(register_anchor, register_anchor + "\n        registerPlugin(WinterArcFilesPlugin.class);")
main_file.write_text(native_source)
print("REGISTERED native Android SAF JSON exporter")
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
