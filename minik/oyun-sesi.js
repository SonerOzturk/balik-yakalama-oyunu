function createFishingAudio(musicButton) {
  const clips = {
    cast: ['misina.mp3', .55], splash: ['su.mp3', .55], reel: ['cirpinma.mp3', .53],
    guide: ['irem-basla.mp3', .9], bite: ['irem-cek.mp3', .94],
    win: ['irem-tebrik.mp3', .94], release: ['irem-gole.mp3', .93],
    music: ['gol-muzigi.mp3', .19]
  };
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) {
    musicButton.disabled = true;
    return null;
  }

  let musicEnabled = true;
  try { musicEnabled = localStorage.getItem('minik_balikci_muzik') !== 'off'; } catch {}
  let soundEnabled = true;
  let ctx, musicGain, effectsGain, music, voice;
  let voiceRequest = 0;
  const buffers = new Map();

  function buffer(key) {
    if (!buffers.has(key)) {
      buffers.set(key, fetch('sesler/' + clips[key][0])
        .then(response => response.ok ? response.arrayBuffer() : null)
        .then(data => data && ctx.decodeAudioData(data))
        .catch(() => null));
    }
    return buffers.get(key);
  }

  function play(data, volume, output, loop = false) {
    const source = ctx.createBufferSource();
    const gain = ctx.createGain();
    gain.gain.value = volume;
    source.buffer = data;
    source.loop = loop;
    source.connect(gain).connect(output);
    source.addEventListener('ended', () => { source.disconnect(); gain.disconnect(); });
    source.start();
    return source;
  }

  function updateMusicGain() {
    if (musicGain) musicGain.gain.setTargetAtTime(voice && soundEnabled ? .38 : 1, ctx.currentTime, .07);
  }

  async function syncMusic() {
    if (!ctx || !musicEnabled || document.hidden) {
      if (music) music.stop();
      music = null;
      return;
    }
    const data = await buffer('music');
    if (!music && musicEnabled && !document.hidden && data) music = play(data, clips.music[1], musicGain, true);
  }

  function updateButton() {
    musicButton.setAttribute('aria-pressed', String(musicEnabled));
    musicButton.title = musicEnabled ? 'Müziği kapat' : 'Müziği aç';
  }

  function cue(key, speaking = false) {
    if (!clips[key]) return false;
    if (!ctx || !soundEnabled) return true;
    const request = speaking ? ++voiceRequest : null;
    buffer(key).then(data => {
      if (!data && key.startsWith('catch-') && request === voiceRequest) {
        cue('win', true);
        return;
      }
      if (!data || !soundEnabled || document.hidden || (speaking && request !== voiceRequest)) return;
      if (!speaking) {
        play(data, clips[key][1], effectsGain);
        return;
      }
      if (voice) voice.stop();
      const source = play(data, clips[key][1], effectsGain);
      voice = source;
      updateMusicGain();
      source.addEventListener('ended', () => {
        if (voice !== source) return;
        voice = null;
        updateMusicGain();
      });
    });
    return true;
  }

  function prepareCatch(id) {
    const key = 'catch-' + id;
    clips[key] = ['irem-' + id + '.mp3', .94];
    if (ctx && soundEnabled) buffer(key);
  }

  function unlock() {
    if (ctx) {
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
      return;
    }
    ctx = new Ctx();
    musicGain = ctx.createGain();
    effectsGain = ctx.createGain();
    effectsGain.gain.value = soundEnabled ? 1 : 0;
    musicGain.connect(ctx.destination);
    effectsGain.connect(ctx.destination);
    ctx.resume().catch(() => {});
    cue('guide', true);
    syncMusic();
  }

  musicButton.addEventListener('click', () => {
    musicEnabled = !musicEnabled;
    try { localStorage.setItem('minik_balikci_muzik', musicEnabled ? 'on' : 'off'); } catch {}
    updateButton();
    unlock();
    syncMusic();
  });
  document.addEventListener('pointerdown', event => {
    if (!event.target.closest('#btn-music, #btn-sound')) unlock();
  });
  document.addEventListener('visibilitychange', syncMusic);
  updateButton();

  return {
    cue, unlock, prepareCatch,
    pauseForAd(paused) {
      if (ctx) (paused ? ctx.suspend() : ctx.resume()).catch(() => {});
    },
    celebrate(id) {
      prepareCatch(id);
      cue('catch-' + id, true);
    },
    setSound(enabled) {
      soundEnabled = enabled;
      if (!ctx) return;
      effectsGain.gain.setTargetAtTime(enabled ? 1 : 0, ctx.currentTime, .025);
      if (!enabled) {
        voiceRequest++;
        if (voice) voice.stop();
        voice = null;
      }
      updateMusicGain();
    }
  };
}
