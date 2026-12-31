// Caly YouTube i CDA: powrot do telewizji klawiszem albo przyciskiem, glosnosc, ramka i wylacznik czasowy.
const SERWER='http://localhost:8910', YT=location.hostname==='www.youtube.com', CDA=location.hostname==='smarttv.cda.pl';
const pytaj = s => chrome.runtime.sendMessage({s}).catch(()=>null);
const idz = (tryb, adres) => pytaj('/tryb?v='+tryb).then(()=>{ location.href=adres; });
const tv = () => idz('gra', SERWER+'/?tv'), zakladki = () => idz('yt', SERWER+'/yt'), cda = () => idz('cda', SERWER+'/cda');
// na stronie glownej YouTube nie ma dokad wracac, wiec Wstecz prowadzi do zakladek
const wstecz = () => CDA ? wsteczCda() : /^#?\/?(\?.*)?$/.test(location.hash) ? zakladki() : document.dispatchEvent(new CustomEvent('tv-wstecz'));
// W CDA na komputerze "wyjdz" nic nie robi, wiec ze strony glownej i ekranow powitalnych sami wracamy do listy darmowych.
// Gdyby inny ekran tez nie reagowal, trzeci Esc pod rzad na tym samym ekranie wychodzi zawsze.
let escIle=0, escGdzie='', escCzas=0;
function wsteczCda(){
  const h=location.hash, teraz=Date.now(); escIle = h===escGdzie && teraz-escCzas<3000 ? escIle+1 : 1; escGdzie=h; escCzas=teraz;
  if (/^#?(home|welcome|welcome-menu|welcome-profile)?$/.test(h) || h.startsWith('#gotovideo') || escIle>=3) return cda();
  document.dispatchEvent(new CustomEvent('tv-wstecz')); }
const PISANIE=/login|register|search/;      // tam Backspace kasuje litery
let gl=null, okno, t, ost=0;
function osd(x, ms=2000){
  if (!okno){ okno=document.createElement('div'); okno.style.cssText='position:fixed;right:5vw;top:5vh;padding:16px 28px;font:36px Arial,sans-serif;color:#fff;background:#111;border-radius:10px;z-index:2147483647'; }
  okno.textContent=x; document.documentElement.append(okno); clearTimeout(t); t=setTimeout(()=>okno.remove(), ms); }
function ustawGlos(){ if (gl) for (const v of document.querySelectorAll('video')){ v.volume=gl.v/100; v.muted=gl.cisza; } }
async function glos(d){ const w=await pytaj('/glos'+(d?'?d='+d:'')); if (!w) return; gl=w; ustawGlos(); if (d) osd(w.cisza?'Wyciszone':'Głośność '+w.v+'%'); }
function akt(){ if (Date.now()-ost>2000){ ost=Date.now(); pytaj('/akt'); } }
addEventListener('keydown', e => {
  akt(); if (e.key==='F11') return e.stopImmediatePropagation();      // okno / caly ekran: robi to przegladarka
  if (e.ctrlKey||e.altKey||e.metaKey) return;
  const k=e.key; let co;
  if (k==='F1'||k==='F2') co=tv; else if (k==='F3') co=zakladki; else if (k==='F6') co=cda;
  else if (CDA && (k==='BrowserBack'||k==='GoBack'||k==='Backspace'&&!PISANIE.test(location.hash)) && e.isTrusted) co=wstecz;
  else if (k==='PageUp') co=()=>glos('up'); else if (k==='PageDown') co=()=>glos('down');
  else if (k==='Escape' && e.isTrusted) co=wstecz;      // to samo, co przycisk Wstecz (ten wysyla sztuczny Esc)
  if (!co) return;
  e.preventDefault(); e.stopImmediatePropagation();
  if (!e.repeat || k.startsWith('Page')) co();
}, true);
addEventListener('pointerdown', akt, true);
glos(); addEventListener('playing', ustawGlos, true);
if (CDA) document.addEventListener('tv-wyjdz', cda);
// przyciski dla myszy: pokazuja sie po jej ruszeniu
let pasek, tp; const skala=()=>{ if (pasek) pasek.style.zoom=Math.max(.6,Math.min(innerWidth/1920,innerHeight/1080)); }; addEventListener('resize',skala);      // w malym oknie mniejsze
const CALY=matchMedia('(display-mode: fullscreen)'), okienko=()=>chrome.runtime.sendMessage({okno:1}).catch(()=>{});
CALY.addEventListener('change', ()=>{ if (pasek){ pasek.remove(); pasek=null; } });
function przyciski(){
  if (!pasek){ pasek=document.createElement('div'); pasek.id='tv-pasek'; pasek.style.cssText='position:fixed;right:2vw;bottom:2vh;max-width:96%;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:12px;z-index:2147483647';
    for (const [n,f] of YT ? [['◀ Wstecz',wstecz],['Zakładki',zakladki],['Telewizja',tv],['Nowości',NOWOSCI.przelacz],['Ciszej',()=>glos('down')],['Głośniej',()=>glos('up')],['Okno',okienko]] : [['◀ Wstecz',wstecz],['Darmowe',cda],['Telewizja',tv],['Nowości',NOWOSCI.przelacz],['Ciszej',()=>glos('down')],['Głośniej',()=>glos('up')],['Okno',okienko]]){
      const b=document.createElement('button'); b.textContent=n==='Okno'&&!CALY.matches?'Cały ekran':n; b.tabIndex=-1; if (n==='Nowości') NOWOSCI.licznik(i=>{ b.textContent=n+(i?' '+i:''); }); b.style.cssText='font:bold 26px Arial,sans-serif;color:#fff;background:#b0202a;border:0;border-radius:10px;padding:16px 26px;cursor:pointer';
      b.addEventListener('mousedown', e=>e.preventDefault()); b.addEventListener('click', e=>{ e.stopPropagation(); f(); }); pasek.append(b); } }
  skala(); if (!pasek.isConnected) document.documentElement.append(pasek);
  document.documentElement.style.cursor=''; clearTimeout(tp); tp=setTimeout(()=>{ if (pasek) pasek.remove(); document.documentElement.style.cursor='none'; }, 4000);
}
addEventListener('mousemove', przyciski, true);
addEventListener('contextmenu', e => { e.preventDefault(); e.stopImmediatePropagation(); wstecz(); }, true);
pytaj('/obraz').then(w => { if (!w || !(w.szer||w.wys)) return; const s=document.documentElement.style;
  s.background='#000'; s.width='100vw'; s.height='100vh'; s.overflow='hidden'; s.transformOrigin='0 0';
  s.transform=`translate(${w.szer}vw,${w.wys}vh) scale(${1-w.szer/50},${1-w.wys/50})`; });
setInterval(async()=>{ const w=await pytaj('/tryb'); if (w && w.tryb==='stop') location.href=SERWER+'/'; }, 10000);
// polecenia z telefonu: strona https nie slyszy programu, wiec dopytuje przez dodatek
function polecenie(m){
  if (m.c==='tryb'){ if (m.v!==(YT?'yt':'cda')) location.href = m.v==='cda' ? SERWER+'/cda' : m.v==='yt' ? SERWER+'/yt' : m.v==='pliki' ? SERWER+'/pliki' : SERWER+'/'; return; }
  if (m.c==='klawisz'){ if (NOWOSCI.klawisz(m.v)) return; const f={F1:tv,F2:tv,F3:zakladki,Escape:wstecz}[m.v]; if (f) return f();
    document.dispatchEvent(new CustomEvent('tv-klawisz',{detail:m.v})); return; }
  if (m.c==='glos'){ gl=m; ustawGlos(); osd(m.cisza?'Wyciszone':'Głośność '+m.v+'%'); } else if (m.c==='ytlista') wstecz();
  const v=document.querySelector('video'); if (!v) return;
  if (m.c==='pauza') v.paused ? v.play() : v.pause(); else if (m.c==='ytprzewin') v.currentTime+=+m.v;
}
(async()=>{ let od=0; while (true){ const w=await pytaj('/czekaj?od='+od); if (!w){ await new Promise(r=>setTimeout(r,3000)); continue; } od=w.od; for (const m of w.m) polecenie(m); } })();
