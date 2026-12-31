// Caly ekran albo okno: strona sama tego nie potrafi, wiec prosi dodatek. F11 robi przegladarka, strona ma go nie ruszac.
if (document.documentElement) document.documentElement.dataset.tvDodatek='1';      // ekran startowy czeka na dodatek, zanim otworzy caly YouTube
document.addEventListener('tv-okno', ()=>chrome.runtime.sendMessage({okno:1}).catch(()=>{}));
addEventListener('keydown', e=>{ if (e.key==='F11') e.stopImmediatePropagation(); }, true);
