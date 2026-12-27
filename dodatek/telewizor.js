// youtube.com/tv dziala tylko na telewizorach, wiec na tej jednej stronie przegladarka przedstawia sie jako telewizor
Object.defineProperty(Navigator.prototype, 'userAgent', {configurable:true, get:()=>'Mozilla/5.0 (PS4; Leanback Shell) Gecko/20100101 Firefox/65.0 LeanbackShell/01.00.01.75 Sony PS4/ (PS4, , no, CH)'});
// przycisk Wstecz dla myszy: to samo, co Esc na klawiaturze
const KODY={Escape:27,Enter:13,ArrowLeft:37,ArrowUp:38,ArrowRight:39,ArrowDown:40};
const klawisz = k => { for (const typ of ['keydown','keyup']){
  const e=new KeyboardEvent(typ, {key:k, code:k, bubbles:true, cancelable:true});
  Object.defineProperty(e,'keyCode',{get:()=>KODY[k]}); Object.defineProperty(e,'which',{get:()=>KODY[k]}); (document.activeElement||document.body).dispatchEvent(e); } };
document.addEventListener('tv-wstecz', () => klawisz('Escape'));
document.addEventListener('tv-klawisz', e => { if (KODY[e.detail]) klawisz(e.detail); });
