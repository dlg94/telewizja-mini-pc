// Strony https nie moga same pytac programu na tym komputerze, wiec robi to dodatek. Tylko te adresy:
const WOLNO=['/akt','/tryb','/tryb?v=gra','/tryb?v=yt','/tryb?v=cda','/glos','/glos?d=up','/glos?d=down','/glos?d=mute','/obraz','/yt/nowe','/yt/nowe?cicho=1','/yt/historia'];
chrome.runtime.onMessage.addListener((m, kto, odp) => {
  if (m.okno){ if (kto.tab) przelaczOkno(kto.tab.windowId).catch(()=>{}); return; }
  if (!WOLNO.includes(m.s) && !/^(\/czekaj\?od=\d+|\/yt\/nowe\?ok=[\w,-]*|\/yt\/wlacz\?v=\d+\|[\w-]{11})$/.test(m.s)) return;
  fetch('http://localhost:8910'+m.s).then(r=>r.json()).then(odp).catch(()=>odp(null));
  return true;
});
// Caly ekran albo okno. Program zapamietuje ostatni widok i tak otworzy sie nastepnym razem.
async function przelaczOkno(id){ const o=await chrome.windows.get(id); await chrome.windows.update(id,{state:o.state==='fullscreen'?'normal':'fullscreen'}); }
let widok='';
chrome.windows.onBoundsChanged.addListener(async o=>{ const s=(await chrome.windows.get(o.id).catch(()=>o)).state; if (s==='minimized') return;
  const v=s==='fullscreen'?'caly':'okno'; if (v===widok) return; widok=v;
  fetch('http://localhost:8910/okno',{method:'POST',headers:{'X-TV':'1'},body:JSON.stringify(v)}).catch(()=>{ widok=''; }); });
// Brave po zlym zamknieciu przywraca stare karty telewizji. Kazda trzyma stale polaczenie z programem, a przegladarka
// pozwala na 6, wiec po kilku uruchomieniach strona na ekranie przestawala dzialac. Zostaje tylko karta z wierzchu.
const NASZE=['http://localhost:8910/*','https://www.youtube.com/tv*','https://smarttv.cda.pl/*'];
async function sprzataj(){
  const k=await chrome.tabs.query({url:NASZE}); if (k.length<2) return;
  const okno=await chrome.windows.getLastFocused().catch(()=>({}));
  const ile = t => (t.active?2:0)+(t.windowId===okno.id?1:0);
  k.sort((a,b)=>ile(b)-ile(a)||b.id-a.id);
  await chrome.tabs.remove(k.slice(1).map(t=>t.id)).catch(()=>{});
}
sprzataj(); for (const ms of [1500,4000,8000]) setTimeout(sprzataj, ms);
