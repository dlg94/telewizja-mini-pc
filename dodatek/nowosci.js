// Nowe filmy z zakladek YouTube: dymek na minute, a pod F7 (albo przyciskiem Nowosci) dymek jeszcze raz lub historia.
// Ten sam plik wczytuja nasze strony (z programu) i dodatek (caly YouTube, CDA).
var NOWOSCI = (() => {
  const SERWER='http://localhost:8910', NASZA=['localhost','127.0.0.1'].includes(location.hostname), NA=5, MS=60000;
  const pytaj = s => NASZA ? fetch(s).then(r=>r.ok?r.json():null).catch(()=>null) : chrome.runtime.sendMessage({s}).catch(()=>null);
  let nowe=[], hist=[], okno=null, co='', str=0, wyb=0, pilot=false, pola=[], tK, czekam=false; const sluchacze=[], zjedzone=new Set();
  const ja={graj:null, licznik(f){ sluchacze.push(f); f(nowe.length); }, przelacz, klawisz, otwarte:()=>!!okno};
  const policz=()=>sluchacze.forEach(f=>f(nowe.length));
  const kiedy=d=>{ const g=(Date.now()-new Date(d))/36e5; return g<1?'przed chwilą':g<24?Math.floor(g)+' godz. temu':g<48?'wczoraj':Math.floor(g/24)+' dni temu'; };
  // style tylko przez cssText: strony YouTube nie wpuszczaja wlasnych arkuszy, a "all:initial" odcina ich wyglad
  function el(t, styl, x){ const e=document.createElement(t); e.style.cssText='all:initial;box-sizing:border-box;display:block;cursor:inherit;color:#fff;font-family:Arial,sans-serif;'+styl.replace(/([\d.]+)vw/g,'calc($1*min(1vw,1.77vh))');      // na niskim oknie wszystko mniejsze
    if (x!=null) e.textContent=x; return e; }
  function pole(e, f){ e.tabIndex=-1; e.style.border='4px solid transparent'; if (f){ e.addEventListener('click', f); pola.push({e,f}); } else e.style.opacity=.35; return e; }
  function film(f){ const d=el('div','background:#262c3a;border-radius:.5vw;padding:.7vw 1vw;margin-bottom:.7vw');
    d.append(el('div','font-size:1.45vw;font-weight:bold;line-height:1.25;max-height:2.5em;overflow:hidden','▶ '+f.t), el('div','font-size:1.1vw;color:#c8ccd4;margin-top:.3vw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis',(f.nowy?'NOWY  ·  ':'')+f.z+'  ·  '+f.k+'  ·  '+kiedy(f.d)));
    return pole(d, ()=>wlacz(f)); }
  const guz=(t,kolor,f)=>pole(el('div','flex:1;text-align:center;font-size:1.5vw;font-weight:bold;padding:1vw .5vw;border-radius:.5vw;white-space:nowrap;background:'+kolor,t), f);
  function rysuj(tytul, prawo, tresc, guziki){
    if (!okno){ okno=el('div','position:fixed;right:3vw;top:4vh;width:46vw;max-height:92vh;overflow:hidden;padding:1.3vw;background:#14161c;border:.15vw solid #444b5c;border-radius:1vw;z-index:2147483647'); okno.id='tv-nowosci';
      for (const n of ['click','pointerdown','mousedown','wheel']) okno.addEventListener(n, e=>{ e.stopPropagation(); if (n==='mousedown') e.preventDefault(); }); }
    const g=el('div','display:flex;justify-content:space-between;margin-bottom:1vw'), d=el('div','display:flex;gap:.8vw;margin-top:.4vw'); g.append(el('div','font-size:1.7vw;font-weight:bold;color:#ffd54a',tytul), el('div','font-size:1.3vw;color:#c8ccd4',prawo)); d.append(...guziki());
    okno.replaceChildren(g, ...tresc, d); if (!okno.isConnected) document.documentElement.append(okno); podswietl(); }
  function podswietl(){ wyb=Math.max(0,Math.min(pola.length-1,wyb)); pola.forEach((p,i)=>{ p.e.style.borderColor=pilot&&i===wyb?'#fff':'transparent'; }); }
  function przedluz(ms=MS){ clearTimeout(tK); tK=setTimeout(schowaj, ms); }
  function dymek(ms){ co='nowe'; pola=[]; wyb=0; const n=nowe.length, t=nowe.slice(0,3).map(film); if (n>3) t.push(el('div','font-size:1.2vw;color:#c8ccd4;margin:0 0 .7vw .3vw','i jeszcze '+(n-3)));
    rysuj(n===1?'Nowy film na YouTube':'Nowe filmy na YouTube: '+n, pilot?'':'F7: wybór z klawiatury', t, ()=>[guz('OK','#1b6e3a',potwierdz), guz('Historia','#2b303a',()=>{ cicho(); historia(); })]); przedluz(ms); }
  function pokazHist(s, blad){ const naGuz=co==='hist'&&wyb>=ileFilmow(), dalej=s>str, ile=Math.max(1,Math.ceil(hist.length/NA)); co='hist'; str=s=Math.max(0,Math.min(ile-1,s)); pola=[];
    const t=hist.slice(s*NA,(s+1)*NA).map(film), n=t.length; if (!n) t.push(el('div','font-size:1.4vw;line-height:1.4;margin-bottom:1vw',blad?'Nie udało się wczytać historii.':'Jeszcze nic tu nie ma. Filmy trafiają tu razem z powiadomieniem.'));
    wyb=naGuz ? n+(dalej&&s&&s<ile-1?1:0) : 0;
    rysuj('Historia powiadomień', ile>1?(s+1)+' / '+ile:'', t, ()=>[...(ile>1?[guz('◀ Nowsze','#2b303a',s?()=>pokazHist(s-1):null), guz('Starsze ▶','#2b303a',s<ile-1?()=>pokazHist(s+1):null)]:[]), guz('Zamknij','#1b6e3a',schowaj)]); przedluz(); }
  const ileFilmow=()=>co==='hist'?Math.min(NA,hist.length-str*NA):Math.min(3,nowe.length);
  async function historia(){ if (czekam) return; czekam=true; pilot=true; const h=await pytaj('/yt/historia'); czekam=false; if (h) hist=h; if (co!=='hist') wyb=0; co=''; pokazHist(0,!h); }
  function schowaj(){ clearTimeout(tK); if (okno) okno.remove(); if (co==='nowe') cicho(); okno=null; co=''; pilot=false; pola=[]; }
  const cicho=()=>pytaj('/yt/nowe?cicho=1');      // zeby ten sam dymek nie wyskoczyl znowu na nastepnym ekranie
  const widziane=idy=>{ nowe=nowe.filter(f=>!idy.includes(f.id)); policz(); return pytaj('/yt/nowe?ok='+idy.join(',')); };
  function potwierdz(){ const idy=nowe.map(f=>f.id); schowaj(); widziane(idy); }
  async function wlacz(f){ schowaj(); widziane([f.id]); if (ja.graj && ja.graj(f)) return;
    if (await pytaj('/yt/wlacz?v='+f.nr+'|'+f.id)) location.href=(NASZA?'':SERWER)+'/yt'; }
  function przelacz(){ if (okno && (pilot || co==='hist')) return schowaj(); pilot=true; if (okno){ wyb=0; return dymek(); } nowe.length ? dymek() : historia(); }
  // true = klawisz zuzyty przez dymek
  function klawisz(k, powt){
    if (k==='F7'){ if (!powt) przelacz(); return true; }
    if (!okno || !pilot || ['Shift','Control','Alt','Meta','AltGraph','CapsLock','PageUp','PageDown'].includes(k) || k.startsWith('Audio')) return false;
    if (/^F\d+$/.test(k)){ schowaj(); return false; }
    przedluz(); const n=ileFilmow();
    if (k==='Enter'||k===' '){ if (!powt && pola[wyb]) pola[wyb].f(); }
    else if (k==='ArrowUp'||k==='ArrowDown'||(k==='ArrowLeft'||k==='ArrowRight')&&wyb>=n){ wyb+=k==='ArrowDown'||k==='ArrowRight'?1:-1; podswietl(); }
    else if (k==='ArrowLeft'||k==='ArrowRight'){ const s=str+(k==='ArrowRight'?1:-1); if (co==='hist' && s>=0 && s*NA<hist.length) pokazHist(s); }
    else if (!powt) schowaj();
    return true; }
  addEventListener('keydown', e => { if (e.ctrlKey||e.altKey||e.metaKey||!klawisz(e.key,e.repeat)) return; zjedzone.add(e.key); e.preventDefault(); e.stopImmediatePropagation(); pytaj('/akt'); }, true);
  addEventListener('keyup', e => { if (zjedzone.delete(e.key)){ e.preventDefault(); e.stopImmediatePropagation(); } }, true);
  async function sprawdz(){ if (document.hidden) return; const w=await pytaj('/yt/nowe'); if (!w || !w.filmy) return; nowe=w.filmy; policz();
    if (pilot || co==='hist' || czekam) return;      // ktos wlasnie wybiera z listy
    if (w.ile>0 && nowe.length) dymek(w.ile*1000); else if (co==='nowe') schowaj(); }
  setTimeout(sprawdz, 1500); setInterval(sprawdz, 60000); document.addEventListener('visibilitychange', sprawdz);
  return ja;
})();
