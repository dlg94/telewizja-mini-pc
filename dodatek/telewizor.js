// youtube.com/tv dziala tylko na telewizorach, wiec na tej jednej stronie przegladarka przedstawia sie jako telewizor
Object.defineProperty(Navigator.prototype, 'userAgent', {configurable:true, get:()=>'Mozilla/5.0 (PS4; Leanback Shell) Gecko/20100101 Firefox/65.0 LeanbackShell/01.00.01.75 Sony PS4/ (PS4, , no, CH)'});
// YouTube na telewizorze zatrzymuje film, gdy okno przestaje byc aktywne. Na komputerze to zwykle klikniecie obok, wiec film gra dalej.
// Zaslonieta albo zminimalizowana karta zatrzymuje sie jak dotad (visibilitychange).
addEventListener('blur', e => { if (e.target===window) e.stopImmediatePropagation(); }, true);
// przycisk Wstecz dla myszy: to samo, co Esc na klawiaturze
const KODY={Escape:27,Enter:13,ArrowLeft:37,ArrowUp:38,ArrowRight:39,ArrowDown:40};
const klawisz = k => { for (const typ of ['keydown','keyup']){
  const e=new KeyboardEvent(typ, {key:k, code:k, bubbles:true, cancelable:true});
  Object.defineProperty(e,'keyCode',{get:()=>KODY[k]}); Object.defineProperty(e,'which',{get:()=>KODY[k]}); (document.activeElement||document.body).dispatchEvent(e); } };
document.addEventListener('tv-wstecz', () => klawisz('Escape'));
document.addEventListener('tv-klawisz', e => { if (KODY[e.detail]) klawisz(e.detail); });
// Miniatury: YouTube przysyla 320x180 i rozciaga je na kafle szerokie nawet na 720 punktow. Podmieniamy na 1280x720;
// gdy film takiej nie ma, serwer oddaje szary obrazek 120x90 i zostaje ta od YouTube.
const DUZE=new Map(), DO_ZM=/url\("?(https:\/\/i\.ytimg\.com\/)vi(?:_webp)?\/([\w-]{11})\/(?:hq|mq|sd)default(_[\w-]+)?\.(?:jpg|webp)(?:\?[^")]*)?"?\)/;
function duza(u){ if (!DUZE.has(u)){ if (DUZE.size>600) DUZE.clear(); DUZE.set(u, new Promise(ok=>{ const i=new Image(); i.onload=()=>ok(i.naturalWidth>=1000); i.onerror=()=>ok(false); i.src=u; })); } return DUZE.get(u); }
function wyostrz(e){ const b=e.style && e.style.backgroundImage, m=b && b.match(DO_ZM); if (!m) return;
  const p=m[1]+'vi_webp/'+m[2]+'/hq720', wstaw=u=>duza(u).then(ok=>{ if (ok && e.style.backgroundImage===b) e.style.backgroundImage='url("'+u+'")'; return ok; });
  wstaw(p+(m[3]||'')+'.webp').then(ok=>{ if (!ok && m[3]) wstaw(p+'.webp'); }); }      // _custom_: jedna z kilku miniatur autora, duza bywa tylko glowna
new MutationObserver(zm=>{ for (const z of zm) if (z.type==='attributes') wyostrz(z.target); else for (const n of z.addedNodes) if (n.nodeType===1){ wyostrz(n); n.querySelectorAll('[style*="ytimg"]').forEach(wyostrz); } })
  .observe(document, {subtree:true, childList:true, attributes:true, attributeFilter:['style']});
