function setupPreferences(tournament, audio) {
  const el = id => document.getElementById(id);
  const modal = el('settings'), store = el('store'), parent = el('parent');
  const buy = el('buy'), restore = el('restore'), info = el('store-info');
  const ios = window.webkit?.messageHandlers?.minik;
  const native = window.MinikStore || ios;
  const send = action => ios ? ios.postMessage(action) : window.MinikStore?.send(action);
  let answer, pending, owned = false, showing = false, ready = false;
  el('btn-music').hidden = tournament;
  el('btn-settings').onclick = () => {
    modal.showModal();
    if (native && !tournament) send('status');
  };
  el('settings-close').onclick = () => modal.close();
  modal.onclick = e => { if (e.target === modal) modal.close(); };
  modal.onclose = () => { store.classList.remove('checking'); parent.hidden = true; pending = null; };
  const full = el('fullscreen');
  full.hidden = !!native || !document.fullscreenEnabled || matchMedia('(display-mode: fullscreen)').matches;
  full.onclick = async () => {
    modal.close();
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { full.hidden = true; }
  };
  document.addEventListener('fullscreenchange', () => {
    full.textContent = document.fullscreenElement ? '⛶ Tam ekrandan çık' : '⛶ Tam ekran';
  });
  store.hidden = !native || tournament;
  function challenge(action) {
    const a = Math.floor(Math.random()*8)+3, b = Math.floor(Math.random()*8)+2;
    answer = a+b;
    pending = action;
    el('problem').textContent = a+' + '+b+' = ?';
    parent.hidden = false;
    store.classList.add('checking');
    el('answer').value = '';
    el('answer').focus();
  }
  buy.onclick = () => challenge('buy');
  restore.onclick = () => challenge('restore');
  parent.onsubmit = e => {
    e.preventDefault();
    if (!pending) return;
    if (Number(el('answer').value) !== answer) {
      modal.close();
      return;
    }
    parent.hidden = true;
    store.classList.remove('checking');
    info.textContent = 'Mağazaya bağlanılıyor…';
    send(pending);
    pending = null;
  };
  window.minikEvent = (type, value) => {
    if (type === 'ad') {
      showing = value === 'open';
      audio?.pauseForAd(showing);
      return;
    }
    if (type === 'price') {
      ready = !!value;
      buy.textContent = ready ? 'Reklamsız oyun · '+value : 'Reklamsız oyun';
    }
    if (type === 'owned') owned = value === 'yes';
    if (owned) { store.classList.remove("checking"); parent.hidden = true; pending = null; }
    buy.hidden = restore.hidden = owned;
    buy.disabled = !ready;
    info.textContent = owned ? '✓ Reklamsız oyun etkin' :
      type === 'message' ? value : ready ? 'Tek seferlik satın alma' : 'Ürün şu anda mağazada mevcut değil.';
  };
  if (native && !tournament) send('status');
  return {
    paused: () => modal.open || showing,
    afterCatch(count) {
      if (!native || tournament || owned || count % 10 !== 0) return;
      // Trigger at the natural pause after landing, before another cast can start.
      if (!document.hidden && !modal.open && !showing) send('ad');
    }
  };
}
