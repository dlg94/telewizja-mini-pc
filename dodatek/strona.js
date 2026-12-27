// Caly YouTube i kalendarz: powrot do telewizji klawiszem albo przyciskiem, glosnosc, ramka i wylacznik czasowy.
const SERWER='http://localhost:8910', YT=location.hostname==='www.youtube.com';
const pytaj = s => chrome.runtime.sendMessage({s}).catch(()=>null);
const idz = (tryb, adres) => pytaj('/tryb?v='+tryb).then(()=>{ location.href=adres; });
const tv = () => idz('gra', SERWER+'/?tv'), zakladki = () => idz('yt', SERWER+'/yt'), kal = () => idz('kal','https://kalendarz.d4g.pl/');
// na stronie glownej YouTube nie ma dokad wracac, wiec Wstecz prowadzi do zakladek
const wstecz = () => /^#?\/?(\?.*)?$/.test(location.hash) ? zakladki() : document.dispatchEvent(new CustomEvent('tv-wstecz'));
let gl=null, okno, t, ost=0;
function osd(x, ms=2000){
  if (!okno){ okno=document.createElement('div'); okno.style.cssText='position:fixed;right:5vw;top:5vh;padding:16px 28px;font:36px Arial,sans-serif;color:#fff;background:#111;border-radius:10px;z-index:2147483647'; }
  okno.textContent=x; document.documentElement.append(okno); clearTimeout(t); t=setTimeout(()=>okno.remove(), ms); }
function ustawGlos(){ if (gl) for (const v of document.querySelectorAll('video')){ v.volume=gl.v/100; v.muted=gl.cisza; } }
async function glos(d){ const w=await pytaj('/glos'+(d?'?d='+d:'')); if (!w) return; gl=w; ustawGlos(); if (d) osd(w.cisza?'Wyciszone':'Głośność '+w.v+'%'); }
function akt(){ if (Date.now()-ost>2000){ ost=Date.now(); pytaj('/akt'); } }
const pisze = () => { const a=document.activeElement; return a && (/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) || a.isContentEditable); };
addEventListener('keydown', e => {
  akt(); if (e.ctrlKey||e.altKey||e.metaKey) return;
  const k=e.key; let co;
  if (k==='F1'||k==='F2') co=tv; else if (k==='F3') co=zakladki; else if (k==='F4') co=YT?kal:tv;
  else if (YT && k==='PageUp') co=()=>glos('up'); else if (YT && k==='PageDown') co=()=>glos('down');
  else if (YT && k==='Escape' && e.isTrusted) co=wstecz;      // to samo, co przycisk Wstecz (ten wysyla sztuczny Esc)
  else if (!YT && k==='Escape' && !pisze()) co=tv;
  if (!co) return;
  e.preventDefault(); e.stopImmediatePropagation();
  if (!e.repeat || k.startsWith('Page')) co();
}, true);
addEventListener('pointerdown', akt, true);
if (YT){ glos(); addEventListener('playing', ustawGlos, true); }
// przyciski dla myszy: pokazuja sie po jej ruszeniu
let pasek, tp;
function przyciski(){
  if (!pasek){ pasek=document.createElement('div'); pasek.id='tv-pasek'; pasek.style.cssText='position:fixed;right:2vw;bottom:2vh;display:flex;gap:12px;z-index:2147483647';
    for (const [n,f] of YT ? [['◀ Wstecz',wstecz],['Zakładki',zakladki],['Telewizja',tv],['Ciszej',()=>glos('down')],['Głośniej',()=>glos('up')]] : [['◀ Telewizja',tv]]){
      const b=document.createElement('button'); b.textContent=n; b.tabIndex=-1; b.style.cssText='font:bold 26px Arial,sans-serif;color:#fff;background:#b0202a;border:0;border-radius:10px;padding:16px 26px;cursor:pointer';
      b.addEventListener('mousedown', e=>e.preventDefault()); b.addEventListener('click', e=>{ e.stopPropagation(); f(); }); pasek.append(b); } }
  if (!pasek.isConnected) document.documentElement.append(pasek);
  document.documentElement.style.cursor=''; clearTimeout(tp); tp=setTimeout(()=>{ pasek.remove(); if (YT) document.documentElement.style.cursor='none'; }, 4000);
}
addEventListener('mousemove', przyciski, true);
if (YT) addEventListener('contextmenu', e => { e.preventDefault(); e.stopImmediatePropagation(); wstecz(); }, true);
if (YT) pytaj('/obraz').then(w => { if (!w || !(w.szer||w.wys)) return; const s=document.documentElement.style;
  s.background='#000'; s.width='100vw'; s.height='100vh'; s.overflow='hidden'; s.transformOrigin='0 0';
  s.transform=`translate(${w.szer}vw,${w.wys}vh) scale(${1-w.szer/50},${1-w.wys/50})`; });
if (YT) setInterval(async()=>{ const w=await pytaj('/tryb'); if (w && w.tryb==='stop') location.href=SERWER+'/'; }, 10000);
// polecenia z telefonu: strona https nie slyszy programu, wiec dopytuje przez dodatek
function polecenie(m){
  if (m.c==='tryb'){ if (m.v!==(YT?'yt':'kal')) location.href = m.v==='kal' ? 'https://kalendarz.d4g.pl/' : m.v==='yt' ? SERWER+'/yt' : SERWER+'/'; return; }
  if (m.c==='klawisz'){ const f={F1:tv,F2:tv,F3:zakladki,F4:YT?kal:tv,Escape:YT?wstecz:tv}[m.v]; if (f) return f();
    if (YT) document.dispatchEvent(new CustomEvent('tv-klawisz',{detail:m.v})); else if (/Up|Down/.test(m.v)) scrollBy({top:m.v==='ArrowUp'?-300:300,behavior:'smooth'}); return; }
  if (!YT) return;
  if (m.c==='glos'){ gl=m; ustawGlos(); osd(m.cisza?'Wyciszone':'Głośność '+m.v+'%'); } else if (m.c==='ytlista') wstecz();
  const v=document.querySelector('video'); if (!v) return;
  if (m.c==='pauza') v.paused ? v.play() : v.pause(); else if (m.c==='ytprzewin') v.currentTime+=+m.v;
}
(async()=>{ let od=0; while (true){ const w=await pytaj('/czekaj?od='+od); if (!w){ await new Promise(r=>setTimeout(r,3000)); continue; } od=w.od; for (const m of w.m) polecenie(m); } })();
