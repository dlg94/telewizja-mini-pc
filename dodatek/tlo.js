// Strony https nie moga same pytac programu na tym komputerze, wiec robi to dodatek. Tylko te adresy:
const WOLNO=['/akt','/tryb','/tryb?v=gra','/tryb?v=yt','/tryb?v=kal','/glos','/glos?d=up','/glos?d=down','/glos?d=mute','/obraz'];
chrome.runtime.onMessage.addListener((m, kto, odp) => {
  if (!WOLNO.includes(m.s) && !/^\/czekaj\?od=\d+$/.test(m.s)) return;
  fetch('http://localhost:8910'+m.s).then(r=>r.json()).then(odp).catch(()=>odp(null));
  return true;
});
// Brave po zlym zamknieciu przywraca stare karty telewizji. Kazda trzyma stale polaczenie z programem, a przegladarka
// pozwala na 6, wiec po kilku uruchomieniach strona na ekranie przestawala dzialac. Zostaje tylko karta z wierzchu.
const NASZE=['http://localhost:8910/*','https://www.youtube.com/tv*','https://kalendarz.d4g.pl/*'];
async function sprzataj(){
  const k=await chrome.tabs.query({url:NASZE}); if (k.length<2) return;
  const okno=await chrome.windows.getLastFocused().catch(()=>({}));
  const ile = t => (t.active?2:0)+(t.windowId===okno.id?1:0);
  k.sort((a,b)=>ile(b)-ile(a)||b.id-a.id);
  await chrome.tabs.remove(k.slice(1).map(t=>t.id)).catch(()=>{});
}
sprzataj(); for (const ms of [1500,4000,8000]) setTimeout(sprzataj, ms);
