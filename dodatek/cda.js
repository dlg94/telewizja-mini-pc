// smarttv.cda.pl: Wstecz to u nich Backspace, a "wyjscie z aplikacji" ma wracac do naszej listy, nie zamykac okna
const KODY={Backspace:8,Enter:13,ArrowLeft:37,ArrowUp:38,ArrowRight:39,ArrowDown:40};
const klawisz = k => { for (const typ of ['keydown','keyup']){
  const e=new KeyboardEvent(typ, {key:k, code:k, bubbles:true, cancelable:true});
  Object.defineProperty(e,'keyCode',{get:()=>KODY[k]}); Object.defineProperty(e,'which',{get:()=>KODY[k]}); (document.activeElement||document.body||document).dispatchEvent(e); } };
document.addEventListener('tv-wstecz', () => klawisz('Backspace'));
document.addEventListener('tv-klawisz', e => { if (KODY[e.detail]) klawisz(e.detail); });
window.close = () => document.dispatchEvent(new CustomEvent('tv-wyjdz'));
// Ekrany logowania zmieniaja kazda litere na taka, jaka pokazuje ich klawiatura ekranowa (napis na przycisku "a"),
// wiec Shift nie dzialal. Na czas jednego nacisniecia napis dostaje wielkosc litery z prawdziwej klawiatury.
const PRZYCISKI_A='#login-keyboard-a,#login-keyboard-2-a,#register-keyboard-a,#register-keyboard-2-a,#new-login-keyboarda,#new-login-keyboard2-a';
window.addEventListener('keydown', e => {
  const k=e.key; if (!e.isTrusted || !k || k.length!==1 || k.toLowerCase()===k.toUpperCase()) return;
  const jaki = k===k.toUpperCase() ? 'A' : 'a', zmiana=[...document.querySelectorAll(PRZYCISKI_A)].filter(b=>/^a$/i.test(b.textContent)&&b.textContent!==jaki);
  if (!zmiana.length) return;
  const byly=zmiana.map(b=>b.textContent); zmiana.forEach(b=>{ b.textContent=jaki; }); setTimeout(()=>zmiana.forEach((b,i)=>{ b.textContent=byly[i]; }));
}, true);
