function createFishingTournament() {
  if (new URLSearchParams(location.search).get('mod') !== 'turnuva') return null;

  const modes = {
    duel: { name: 'Gölet Düellosu', seconds: 60, rule: 'Tuttuğun her balık puan getirir. Süre sonunda en çok puanı toplayan kazanır.', label: 'puan' },
    weight: { name: 'İri Av Kupası', seconds: 90, rule: 'Sadece en ağır avın sayılır. Rakibinden daha ağır bir balık yakala.', label: 'g' }
  };
  const schedule = [[10, 26, 260], [22, 39, 380], [35, 31, 520], [48, 47, 430], [57, 29, 615], [70, 51, 720], [84, 32, 790]];
  const format = new Intl.NumberFormat('tr-TR');
  const recordKey = 'kiyi_kupasi_rekorlar_v1';
  let records = {};
  try {
    records = JSON.parse(localStorage.getItem(recordKey)) || {};
  } catch {
    // Turnuva, depolama kapalıyken de oynanabilir.
  }

  const root = document.createElement('main');
  root.id = 'kiyi-kupasi';
  root.dataset.round = 'ready';
  root.innerHTML = `
      <section class="kk-arena" aria-labelledby="kk-title">
        <div class="kk-stage">
          <button id="kk-start" class="kk-primary" type="button" disabled>Yarışı başlat</button>
        </div>
        <header class="kk-header">
          <div><p class="kk-location">AKDENİZ AÇIKLARI</p><h1 id="kk-title"></h1></div>
          <div class="kk-nav"><button id="kk-options" type="button" aria-haspopup="dialog">Ayarlar</button></div>
        </header>
        <div class="kk-scoreboard">
          <div class="kk-side"><span>Sen</span><strong id="kk-player">0</strong></div>
          <div class="kk-clock"><span>SÜRE</span><strong id="kk-time" role="timer">1:00</strong></div>
          <div class="kk-side kk-rival"><span>Rakip · Bilgisayar</span><strong id="kk-rival">0</strong></div>
        </div>
        <div class="kk-feed" role="status"></div>
      </section>
      <dialog class="kk-panel" aria-labelledby="kk-options-title">
        <header class="kk-panel-head"><h2 id="kk-options-title">Yarış ayarları</h2><button class="kk-options-close" type="button" aria-label="Ayarları kapat" autofocus>×</button></header>
        <div class="kk-modes" aria-label="Yarış türü">
          <button type="button" data-match="duel" aria-pressed="true"><span>Gölet Düellosu</span><small>60 sn</small></button>
          <button type="button" data-match="weight" aria-pressed="false"><span>İri Av Kupası</span><small>90 sn</small></button>
        </div>
        <p id="kk-rule"></p>
        <fieldset class="kk-bait">
          <legend>Yem seçimi</legend>
          <div>
            <button type="button" data-bait="mixed" aria-pressed="true">Karışık</button>
            <button type="button" data-bait="small" aria-pressed="false">Küçük av</button>
            <button type="button" data-bait="large" aria-pressed="false">İri av</button>
          </div>
          <p id="kk-bait-hint">Her boydan canlı yeme gelebilir.</p>
        </fieldset>
        <div class="kk-best"><span>Kişisel rekor</span><strong id="kk-best">0 puan</strong></div>
        <div class="kk-collection"></div>
        <a class="kk-back" href="./">Serbest ava dön</a>
      </dialog>
    <dialog class="kk-results" aria-labelledby="kk-result-title">
      <h2 id="kk-result-title"></h2>
      <p id="kk-result-summary"></p>
      <p id="kk-result-record" hidden>Yeni kişisel rekor!</p>
      <button type="button" id="kk-again" class="kk-primary" autofocus>Tekrar yarış</button>
      <button type="button" class="kk-close">Yarış ayarlarına dön</button>
    </dialog>
  `;
  const get = selector => root.querySelector(selector);
  const start = get('#kk-start');
  const result = get('.kk-results');
  const options = get('.kk-panel');
  const feed = get('.kk-feed');
  const choices = [...root.querySelectorAll('[data-match], [data-bait]')];
  const game = document.getElementById('game-container');
  const nav = get('.kk-nav');
  nav.append(document.getElementById('btn-settings'));
  get('.kk-collection').append(document.getElementById('btn-bucket'));
  document.body.classList.add('tournament-page');
  document.title = 'Kıyı Kupası | Turnuva';
  const css = document.createElement('link');
  css.rel = 'stylesheet';
  css.href = 'turnuva.css';
  css.addEventListener('load', () => window.dispatchEvent(new Event('resize')), { once: true });
  document.head.append(css);
  document.body.prepend(root);
  get('.kk-stage').prepend(game);

  let mode = 'duel';
  let bait = 'mixed';
  let round = null;
  let ready = false;
  let syncControls = () => {};

  const scoreText = score => `${format.format(score)} ${modes[mode].label}`;
  function showScore() {
    const seconds = Math.ceil(round?.remaining ?? modes[mode].seconds);
    get('#kk-time').textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    get('#kk-player').textContent = format.format(round?.player ?? 0);
    get('#kk-rival').textContent = format.format(round?.rival ?? 0);
  }

  function showSettings() {
    get('#kk-title').textContent = modes[mode].name;
    get('#kk-rule').textContent = modes[mode].rule;
    get('#kk-best').textContent = scoreText(records[mode] || 0);
    for (const button of choices) {
      button.setAttribute('aria-pressed', String(button.dataset.match === mode || button.dataset.bait === bait));
      button.disabled = Boolean(round?.active);
    }
    get('#kk-bait-hint').textContent = {
      mixed: 'Her boydan canlı yeme gelebilir.',
      small: 'Küçük balıkların yemi seçme ihtimali artar.',
      large: 'İri balıkların yemi seçme ihtimali artar.'
    }[bait];
    showScore();
  }

  function startRound() {
    if (!ready || round?.active) return;
    if (result.open) result.close();
    round = { active: true, remaining: modes[mode].seconds, player: 0, rival: 0, caught: 0, next: 0, second: -1 };
    root.dataset.round = 'playing';
    showSettings();
    feed.textContent = '';
    syncControls();
    document.getElementById('btn-action').focus({ preventScroll: true });
  }

  function finishRound() {
    if (!round?.active) return;
    round.active = false;
    const record = round.player > (records[mode] || 0);
    if (record) {
      records[mode] = round.player;
      try {
        localStorage.setItem(recordKey, JSON.stringify(records));
      } catch {
        // Rekor bu oturumda görülebilir.
      }
    }
    root.dataset.round = 'finished';
    showSettings();
    syncControls();
    feed.textContent = `Yarış bitti · ${round.caught} av · ${scoreText(round.player)}`;
    get('#kk-result-title').textContent = round.player === round.rival ? 'Berabere!' : round.player > round.rival ? 'Kupayı kazandın!' : 'Bu yarışı rakibin kazandı';
    get('#kk-result-summary').textContent = `Sen ${scoreText(round.player)} · Rakip ${scoreText(round.rival)}`;
    get('#kk-result-record').hidden = !record;
    result.showModal();
  }

  for (const button of choices) {
    button.addEventListener('click', () => {
      if (round?.active) return;
      if (button.dataset.match) {
        mode = button.dataset.match;
        round = null;
        root.dataset.round = 'ready';
        feed.textContent = '';
      } else {
        bait = button.dataset.bait;
      }
      showSettings();
    });
  }
  start.addEventListener('click', startRound);
  get('#kk-options').addEventListener('click', () => options.showModal());
  get('.kk-options-close').addEventListener('click', () => options.close());
  get('#kk-again').addEventListener('click', startRound);
  get('.kk-close').addEventListener('click', () => result.close());
  showSettings();

  return {
    enable(sync) {
      ready = true;
      syncControls = sync;
      start.disabled = false;
    },
    canFish() {
      return Boolean(round?.active && round.remaining > 0);
    },
    isPaused() {
      return options.open;
    },
    tick(seconds, landing) {
      if (!round?.active) return false;
      round.remaining = Math.max(0, round.remaining - seconds);
      const elapsed = modes[mode].seconds - round.remaining;
      while (round.next < schedule.length && schedule[round.next][0] <= elapsed) {
        const [, points, weight] = schedule[round.next++];
        round.rival = mode === 'duel' ? round.rival + points : Math.max(round.rival, weight);
      }
      const visibleSecond = Math.ceil(round.remaining);
      if (visibleSecond !== round.second) {
        round.second = visibleSecond;
        showScore();
      }
      if (round.remaining === 0 && !landing) {
        finishRound();
        return true;
      }
      return false;
    },
    catch(species, grams) {
      if (!round?.active) return;
      const points = species.points + Math.round(grams / 40);
      round.player = mode === 'duel' ? round.player + points : Math.max(round.player, grams);
      round.caught++;
      showScore();
      feed.textContent = `${species.emoji} ${species.name} · ${format.format(grams)} g${mode === 'duel' ? ` · +${points} puan` : ''}`;
      if (round.remaining === 0) finishRound();
    },
    baitDistance(species, distance) {
      const preferred = (bait === 'small' && species.scale < 0.95) || (bait === 'large' && species.scale >= 1.2);
      return preferred ? distance * 0.56 : distance;
    }
  };
}
