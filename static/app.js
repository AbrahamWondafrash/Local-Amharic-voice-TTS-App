// Amharic Voice Studio Frontend Application

// Conditional polyfill for Popover API when native support is missing
if (!Object.hasOwn(HTMLElement.prototype, "popover")) {
  import("https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js").catch(() => {});
}

const state = {
  catalog: null,
  voices: [],
  outputs: [],
  activeClip: null,
  activeMode: "design", // "design" | "clone"
  selectedEngine: "omnivoice-amharic",
  selectedVoiceId: null,
  selectedSex: "female",
  selectedAge: "young_adult",
  selectedEmotion: "neutral",
  promptIndex: 0,
  recordedTakes: [], // [{ blob, url, durationSec, name }]
  mediaRecorder: null,
  micStream: null,
  micChunks: [],
  micTimerId: null,
  micStartedAt: 0,
  micAnalyser: null,
  micAnimId: null,
  previewAudio: null,
  previewVoiceId: null,
  editingVoiceId: null,
};

const els = {
  hardwareText: document.getElementById("hardware-text"),
  textInput: document.getElementById("amharic-text"),
  textStats: document.getElementById("text-stats"),
  samplePills: document.getElementById("sample-pills"),
  nonverbalChips: document.getElementById("nonverbal-chips"),
  optNormalize: document.getElementById("opt-normalize"),
  optCollapseHomophones: document.getElementById("opt-collapse-homophones"),
  normPreviewText: document.getElementById("norm-preview-text"),
  normPreviewDetails: document.getElementById("norm-preview-details"),

  tablist: document.querySelector("#studio-tabs .tablist"),
  tabs: Array.from(document.querySelectorAll('#studio-tabs [role="tab"]')),
  panels: Array.from(document.querySelectorAll('#studio-tabs [role="tabpanel"]')),

  sexOptions: document.getElementById("sex-options"),
  ageOptions: document.getElementById("age-options"),
  emotionOptions: document.getElementById("emotion-options"),
  ctrlEmotionIntensity: document.getElementById("ctrl-emotion-intensity"),
  valEmotionIntensity: document.getElementById("val-emotion-intensity"),
  ctrlPitch: document.getElementById("ctrl-pitch"),
  valPitch: document.getElementById("val-pitch"),
  ctrlFormant: document.getElementById("ctrl-formant"),
  valFormant: document.getElementById("val-formant"),
  ctrlSpeed: document.getElementById("ctrl-speed"),
  valSpeed: document.getElementById("val-speed"),
  ctrlWarmth: document.getElementById("ctrl-warmth"),
  valWarmth: document.getElementById("val-warmth"),
  ctrlSeed: document.getElementById("ctrl-seed"),
  btnClearSeed: document.getElementById("btn-clear-seed"),
  btnRollSeed: document.getElementById("btn-roll-seed"),
  ctrlShaping: document.getElementById("ctrl-shaping"),
  btnResetControls: document.getElementById("btn-reset-controls"),
  btnRandomizeParams: document.getElementById("btn-randomize-params"),
  btnRandomSpeak: document.getElementById("btn-random-speak"),

  voiceBankList: document.getElementById("voice-bank-list"),
  voiceBankEmpty: document.getElementById("voice-bank-empty"),
  cloneEmotionSelect: document.getElementById("clone-emotion-select"),
  cloneSpeed: document.getElementById("clone-speed"),
  valCloneSpeed: document.getElementById("val-clone-speed"),
  cloneShaping: document.getElementById("clone-shaping"),

  engineCards: document.getElementById("engine-cards"),
  edgeVoiceBox: document.getElementById("edge-voice-box"),
  ctrlEdgeVoice: document.getElementById("ctrl-edge-voice"),
  btnLoadAllEdge: document.getElementById("btn-load-all-edge"),
  ctrlSteps: document.getElementById("ctrl-steps"),
  valSteps: document.getElementById("val-steps"),
  ctrlCfg: document.getElementById("ctrl-cfg"),
  valCfg: document.getElementById("val-cfg"),
  btnPreloadModel: document.getElementById("btn-preload-model"),
  btnUnloadModel: document.getElementById("btn-unload-model"),

  summaryEngineBadge: document.getElementById("summary-engine-badge"),
  summaryVoiceText: document.getElementById("summary-voice-text"),
  btnGenerate: document.getElementById("btn-generate"),
  genProgress: document.getElementById("generation-progress"),
  genProgressLabel: document.getElementById("generation-progress-label"),

  playerEmpty: document.getElementById("player-empty"),
  playerActive: document.getElementById("player-active"),
  playerDurationBadge: document.getElementById("player-duration-badge"),
  playerVoiceLabel: document.getElementById("player-voice-label"),
  playerEngineMeta: document.getElementById("player-engine-meta"),
  waveformCanvas: document.getElementById("waveform-canvas"),
  audioEl: document.getElementById("audio-element"),
  btnPlayPause: document.getElementById("btn-play-pause"),
  audioSeek: document.getElementById("audio-seek"),
  audioTime: document.getElementById("audio-time"),
  playbackRate: document.getElementById("playback-rate"),
  btnSaveAsVoice: document.getElementById("btn-save-as-voice"),
  expWav: document.getElementById("exp-wav"),
  expMp3: document.getElementById("exp-mp3"),
  expOgg: document.getElementById("exp-ogg"),
  expFlac: document.getElementById("exp-flac"),
  expM4a: document.getElementById("exp-m4a"),
  detailSpokenText: document.getElementById("detail-spoken-text"),
  detailSeed: document.getElementById("detail-seed"),
  detailInstruct: document.getElementById("detail-instruct"),

  historyList: document.getElementById("history-list"),
  historyEmpty: document.getElementById("history-empty"),
  btnRefreshHistory: document.getElementById("btn-refresh-history"),

  trainerDialog: document.getElementById("trainer-dialog"),
  trainerForm: document.getElementById("trainer-form"),
  openTrainerBtn: document.getElementById("open-trainer-btn"),
  openTrainerHeaderBtn: document.getElementById("open-trainer-header-btn"),
  closeTrainerBtn: document.getElementById("close-trainer-btn"),
  cancelTrainerBtn: document.getElementById("cancel-trainer-btn"),
  btnNextPrompt: document.getElementById("btn-next-prompt"),
  trainingScriptText: document.getElementById("training-script-text"),
  btnMicToggle: document.getElementById("btn-mic-toggle"),
  micTimer: document.getElementById("mic-timer"),
  micStatus: document.getElementById("mic-status"),
  micMeter: document.getElementById("mic-meter"),
  recordedClipsList: document.getElementById("recorded-clips-list"),
  trainFiles: document.getElementById("train-files"),
  trainName: document.getElementById("train-name"),
  trainSex: document.getElementById("train-sex"),
  trainAge: document.getElementById("train-age"),
  trainRefText: document.getElementById("train-ref-text"),
  submitTrainerBtn: document.getElementById("submit-trainer-btn"),

  saveVoiceDialog: document.getElementById("save-voice-dialog"),
  saveVoiceForm: document.getElementById("save-voice-form"),
  saveVoiceName: document.getElementById("save-voice-name"),
  closeSaveVoiceBtn: document.getElementById("close-save-voice-btn"),
  cancelSaveVoiceBtn: document.getElementById("cancel-save-voice-btn"),

  settingsDialog: document.getElementById("settings-dialog"),
  openSettingsBtn: document.getElementById("open-settings-btn"),
  closeSettingsBtn: document.getElementById("close-settings-btn"),
  themeRadios: Array.from(document.querySelectorAll('input[name="theme-mode"]')),
  themeSystemLabel: document.getElementById("theme-system-label"),

  toastRegion: document.getElementById("toast-region"),
  ariaAnnouncer: document.getElementById("aria-announcer"),
};

// ---------------- Utilities ----------------

async function api(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") {
        msg = data.detail;
      } else if (Array.isArray(data.detail)) {
        msg = data.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
      }
    } catch (_) {}
    throw new Error(msg);
  }
  return res.json();
}

function formatTime(sec) {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function announce(message) {
  if (typeof document.ariaNotify === "function") {
    document.ariaNotify(message);
  } else {
    els.ariaAnnouncer.textContent = "";
    requestAnimationFrame(() => {
      els.ariaAnnouncer.textContent = message;
    });
  }
}

function showToast(message, isError = false) {
  // Suppress background toasts while a modal dialog is open
  if (document.querySelector("dialog[open]")) {
    announce(message);
    return;
  }

  const toast = document.createElement("div");
  toast.className = `toast-item${isError ? " toast-error" : ""}`;
  toast.setAttribute("popover", "manual");
  toast.id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;

  const span = document.createElement("span");
  span.textContent = message;

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "btn btn-ghost btn-sm";
  closeBtn.textContent = "Dismiss";
  closeBtn.setAttribute("popovertarget", toast.id);
  closeBtn.setAttribute("popovertargetaction", "hide");

  toast.append(span, closeBtn);
  els.toastRegion.appendChild(toast);

  if (typeof toast.showPopover === "function") {
    toast.showPopover();
  } else {
    toast.classList.add(":popover-open");
  }
  announce(message);

  let timer = setTimeout(() => {
    if (!toast.matches(":focus-within")) {
      dismissToast(toast);
    }
  }, isError ? 7000 : 4500);

  toast.addEventListener("focusout", () => {
    clearTimeout(timer);
    timer = setTimeout(() => dismissToast(toast), 2500);
  });

  toast.addEventListener("toggle", (e) => {
    if (e.newState === "closed") {
      clearTimeout(timer);
      toast.remove();
    }
  });
}

function dismissToast(toast) {
  if (!toast.isConnected) return;
  if (typeof toast.hidePopover === "function") {
    try {
      toast.hidePopover();
    } catch (_) {
      toast.remove();
    }
  } else {
    toast.remove();
  }
}

// ---------------- Dialog Setup (closedby fallback + returnValue reset) ----------------

function wireDialog(dialog, closeBtns = []) {
  for (const btn of closeBtns) {
    if (btn) btn.addEventListener("click", () => dialog.close("cancel"));
  }
  dialog.addEventListener("close", () => {
    dialog.returnValue = "";
  });
}

if (!("closedBy" in HTMLDialogElement.prototype)) {
  const outside = (e, dialog) => {
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  };
  for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
    let pressedOutside = false;
    dialog.addEventListener("pointerdown", (e) => {
      pressedOutside = outside(e, dialog);
    });
    dialog.addEventListener("pointerup", (e) => {
      if (pressedOutside && outside(e, dialog)) dialog.close("cancel");
    });
  }
}

// ---------------- Theme Management (light-dark + localStorage) ----------------

function getStoredTheme() {
  try {
    const val = localStorage.getItem("color-scheme");
    return val === "light" || val === "dark" ? val : "system";
  } catch (_) {
    return "system";
  }
}

function applyThemeChoice(choice) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (choice === "light" || choice === "dark") {
    meta.content = choice;
    try {
      localStorage.setItem("color-scheme", choice);
    } catch (_) {}
  } else {
    meta.content = "light dark";
    try {
      localStorage.removeItem("color-scheme");
    } catch (_) {}
  }
  syncThemeUI();
}

function syncThemeUI() {
  const stored = getStoredTheme();
  const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  els.themeSystemLabel.textContent = `System (Currently ${sysDark ? "dark" : "light"})`;
  for (const radio of els.themeRadios) {
    radio.checked = radio.value === stored;
  }
}

for (const radio of els.themeRadios) {
  radio.addEventListener("change", () => {
    if (radio.checked) applyThemeChoice(radio.value);
  });
}

window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", syncThemeUI);
window.addEventListener("storage", (e) => {
  if (e.key === "color-scheme") {
    const val = e.newValue;
    document.querySelector('meta[name="color-scheme"]').content =
      val === "light" || val === "dark" ? val : "light dark";
    syncThemeUI();
  }
});

// ---------------- Tabs (focusgroup + aria-selected + until-found) ----------------

function selectTab(tabBtn, focusTab = false) {
  const targetPanelId = tabBtn.dataset.panel;
  for (const tab of els.tabs) {
    const active = tab === tabBtn;
    tab.setAttribute("aria-selected", String(active));
    tab.toggleAttribute("focusgroupstart", active);
  }
  for (const panel of els.panels) {
    const isTarget = panel.id === targetPanelId;
    if (isTarget) {
      panel.removeAttribute("hidden");
      panel.setAttribute("tabindex", "0");
    } else {
      panel.setAttribute("hidden", "until-found");
      panel.removeAttribute("tabindex");
    }
  }
  if (tabBtn.dataset.mode) {
    state.activeMode = tabBtn.dataset.mode;
    updateSummary();
  }
  if (focusTab) tabBtn.focus();
}

for (const tab of els.tabs) {
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("focus", () => selectTab(tab));
}

els.tablist.addEventListener("keydown", (e) => {
  if (e.key !== "ArrowRight" && e.key !== "ArrowLeft" && e.key !== "Home" && e.key !== "End") {
    return;
  }
  const idx = els.tabs.indexOf(document.activeElement);
  if (idx === -1) return;
  e.preventDefault();
  let nextIdx = idx;
  if (e.key === "ArrowRight") nextIdx = (idx + 1) % els.tabs.length;
  if (e.key === "ArrowLeft") nextIdx = (idx - 1 + els.tabs.length) % els.tabs.length;
  if (e.key === "Home") nextIdx = 0;
  if (e.key === "End") nextIdx = els.tabs.length - 1;
  selectTab(els.tabs[nextIdx], true);
});

for (const panel of els.panels) {
  panel.addEventListener("beforematch", () => {
    const tab = els.tabs.find((t) => t.dataset.panel === panel.id);
    if (tab) selectTab(tab);
  });
}

// ---------------- Catalog & UI Rendering ----------------

function renderRadioPills(container, name, items, selectedVal, onChange) {
  container.replaceChildren();
  for (const item of items) {
    const label = document.createElement("label");
    label.className = "radio-pill";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = name;
    input.value = item.id;
    input.checked = item.id === selectedVal;
    input.addEventListener("change", () => {
      if (input.checked) onChange(item.id);
    });
    const text = document.createElement("span");
    text.textContent = item.label;
    label.append(input, text);
    container.appendChild(label);
  }
}

function renderCatalog() {
  const c = state.catalog;
  if (!c) return;

  // Sample Amharic pills
  els.samplePills.replaceChildren();
  for (const s of c.samples) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip-btn";
    btn.textContent = s.title;
    btn.addEventListener("click", () => {
      els.textInput.value = s.text;
      updateTextStats();
      refreshNormPreview();
    });
    els.samplePills.appendChild(btn);
  }

  // Non-verbal chips
  const existingLabel = els.nonverbalChips.querySelector(".chip-label");
  els.nonverbalChips.replaceChildren(existingLabel);
  for (const tagInfo of c.nonverbal_tags) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip-btn";
    btn.textContent = `${tagInfo.label} ${tagInfo.tag}`;
    btn.addEventListener("click", () => {
      insertAtCursor(els.textInput, ` ${tagInfo.tag} `);
      updateTextStats();
      refreshNormPreview();
    });
    els.nonverbalChips.appendChild(btn);
  }

  // Sex / Age / Emotion
  renderRadioPills(els.sexOptions, "sex", c.sexes, state.selectedSex, (val) => {
    state.selectedSex = val;
    updateSummary();
  });
  renderRadioPills(els.ageOptions, "age", c.ages, state.selectedAge, (val) => {
    state.selectedAge = val;
    updateSummary();
  });
  renderRadioPills(els.emotionOptions, "emotion", c.emotions, state.selectedEmotion, (val) => {
    state.selectedEmotion = val;
    updateSummary();
  });

  // Clone emotion select
  els.cloneEmotionSelect.replaceChildren();
  for (const emo of c.emotions) {
    const opt = document.createElement("option");
    opt.value = emo.id;
    opt.textContent = emo.label;
    els.cloneEmotionSelect.appendChild(opt);
  }

  // Engines
  els.engineCards.replaceChildren();
  for (const eng of c.engines) {
    const label = document.createElement("label");
    label.className = "engine-card";

    const top = document.createElement("div");
    top.className = "engine-card-head";

    const left = document.createElement("span");
    left.style.display = "inline-flex";
    left.style.alignItems = "center";
    left.style.gap = "0.45rem";

    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "engine";
    radio.value = eng.id;
    radio.checked = eng.id === state.selectedEngine;
    radio.addEventListener("change", () => {
      if (radio.checked) {
        state.selectedEngine = eng.id;
        syncEngineUI();
      }
    });

    const title = document.createElement("strong");
    title.textContent = eng.name;
    left.append(radio, title);

    const badge = document.createElement("span");
    badge.className = `badge ${eng.mode === "online" ? "badge-online" : ""}`;
    badge.textContent = eng.mode === "online" ? "Online" : "Offline Local";

    top.append(left, badge);

    const desc = document.createElement("p");
    desc.className = "hint";
    desc.textContent = eng.description;

    label.append(top, desc);
    els.engineCards.appendChild(label);
  }

  // Edge voices
  populateEdgeVoices(c.edge_voices);
  syncEngineUI();
  updateTrainingPrompt();
}

function populateEdgeVoices(voices) {
  const prev = els.ctrlEdgeVoice.value;
  els.ctrlEdgeVoice.replaceChildren();
  for (const v of voices) {
    const opt = document.createElement("option");
    opt.value = v.short_name;
    opt.textContent = `${v.label} (${v.locale})`;
    els.ctrlEdgeVoice.appendChild(opt);
  }
  if (prev && Array.from(els.ctrlEdgeVoice.options).some((o) => o.value === prev)) {
    els.ctrlEdgeVoice.value = prev;
  }
}

function syncEngineUI() {
  const isEdge = state.selectedEngine === "edge-tts";
  els.edgeVoiceBox.hidden = !isEdge;
  const engInfo = state.catalog?.engines.find((e) => e.id === state.selectedEngine);
  if (engInfo) {
    els.summaryEngineBadge.textContent = engInfo.name.split(" (")[0];
  }
  updateSummary();
}

function updateSummary() {
  if (state.activeMode === "clone") {
    const v = state.voices.find((item) => item.id === state.selectedVoiceId);
    els.summaryVoiceText.textContent = v
      ? `My Voice: ${v.name} (${v.duration_sec}s)`
      : "No voice selected — open My Trained Voice to pick or record one";
    els.btnGenerate.textContent = "Generate with My Voice";
  } else {
    const sexLabel = state.catalog?.sexes.find((s) => s.id === state.selectedSex)?.label || state.selectedSex;
    const ageLabel = state.catalog?.ages.find((a) => a.id === state.selectedAge)?.label || state.selectedAge;
    const emoLabel = state.catalog?.emotions.find((e) => e.id === state.selectedEmotion)?.label || state.selectedEmotion;
    const seedNote = els.ctrlSeed.value ? `Seed #${els.ctrlSeed.value}` : "Random seed";
    els.summaryVoiceText.textContent = `${sexLabel} · ${ageLabel} · ${emoLabel} (${seedNote})`;
    els.btnGenerate.textContent = "Generate Amharic Speech";
  }
}

function insertAtCursor(textarea, insertion) {
  const start = textarea.selectionStart ?? textarea.value.length;
  const end = textarea.selectionEnd ?? textarea.value.length;
  textarea.value = textarea.value.slice(0, start) + insertion + textarea.value.slice(end);
  textarea.selectionStart = textarea.selectionEnd = start + insertion.length;
  textarea.focus();
}

// ---------------- Text Stats & Normalization Preview ----------------

let normTimer = null;
function updateTextStats() {
  const txt = els.textInput.value.trim();
  const sents = txt ? txt.split(/[።?!]+/).filter((s) => s.trim()).length : 0;
  els.textStats.textContent = `${txt.length} chars · ${Math.max(sents, txt ? 1 : 0)} sentence(s)`;
}

async function refreshNormPreview() {
  if (!els.normPreviewDetails.open) return;
  const txt = els.textInput.value;
  if (!txt.trim()) {
    els.normPreviewText.textContent = "(empty)";
    return;
  }
  try {
    const data = await api("/api/normalize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: txt,
        preserve_nonverbal_tags: state.selectedEngine.startsWith("omnivoice"),
        collapse_homophones: els.optCollapseHomophones.checked,
      }),
    });
    els.normPreviewText.textContent = data.normalized_text || "(empty)";
  } catch (_) {}
}

els.textInput.addEventListener("input", () => {
  updateTextStats();
  clearTimeout(normTimer);
  normTimer = setTimeout(refreshNormPreview, 250);
});
els.normPreviewDetails.addEventListener("toggle", refreshNormPreview);
els.optCollapseHomophones.addEventListener("change", refreshNormPreview);

// ---------------- Sliders ----------------

function bindSlider(input, output, formatter) {
  const update = () => {
    output.textContent = formatter(Number(input.value));
  };
  input.addEventListener("input", update);
  update();
}

bindSlider(els.ctrlEmotionIntensity, els.valEmotionIntensity, (v) => `${v}%`);
bindSlider(els.ctrlPitch, els.valPitch, (v) => `${v > 0 ? "+" : ""}${v.toFixed(1)} st`);
bindSlider(els.ctrlFormant, els.valFormant, (v) => `${v.toFixed(2)}x`);
bindSlider(els.ctrlSpeed, els.valSpeed, (v) => `${v.toFixed(2)}x`);
bindSlider(els.ctrlWarmth, els.valWarmth, (v) => `${v > 0 ? "+" : ""}${v.toFixed(2)}`);
bindSlider(els.cloneSpeed, els.valCloneSpeed, (v) => `${v.toFixed(2)}x`);
bindSlider(els.ctrlSteps, els.valSteps, (v) => `${v}`);
bindSlider(els.ctrlCfg, els.valCfg, (v) => `${v.toFixed(1)}`);

els.btnClearSeed.addEventListener("click", () => {
  els.ctrlSeed.value = "";
  updateSummary();
});

els.btnRollSeed.addEventListener("click", () => {
  els.ctrlSeed.value = String(Math.floor(Math.random() * 2_000_000_000) + 1);
  updateSummary();
});

els.ctrlSeed.addEventListener("input", updateSummary);

els.btnResetControls.addEventListener("click", () => {
  els.ctrlEmotionIntensity.value = "65";
  els.ctrlPitch.value = "0";
  els.ctrlFormant.value = "1.00";
  els.ctrlSpeed.value = "1.00";
  els.ctrlWarmth.value = "0";
  els.ctrlShaping.checked = true;
  els.ctrlSeed.value = "";
  for (const input of [els.ctrlEmotionIntensity, els.ctrlPitch, els.ctrlFormant, els.ctrlSpeed, els.ctrlWarmth]) {
    input.dispatchEvent(new Event("input"));
  }
  updateSummary();
});

function randomizeVoiceSettings() {
  const c = state.catalog;
  if (!c) return;
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  state.selectedSex = pick(c.sexes).id;
  state.selectedAge = pick(c.ages).id;
  state.selectedEmotion = pick(c.emotions).id;

  renderRadioPills(els.sexOptions, "sex", c.sexes, state.selectedSex, (v) => {
    state.selectedSex = v;
    updateSummary();
  });
  renderRadioPills(els.ageOptions, "age", c.ages, state.selectedAge, (v) => {
    state.selectedAge = v;
    updateSummary();
  });
  renderRadioPills(els.emotionOptions, "emotion", c.emotions, state.selectedEmotion, (v) => {
    state.selectedEmotion = v;
    updateSummary();
  });

  els.ctrlEmotionIntensity.value = String(Math.round((50 + Math.random() * 65) / 5) * 5);
  els.ctrlPitch.value = String((Math.round((Math.random() * 4 - 2) * 2) / 2).toFixed(1));
  els.ctrlFormant.value = String((0.94 + Math.random() * 0.12).toFixed(2));
  els.ctrlSpeed.value = String((0.9 + Math.random() * 0.25).toFixed(2));
  els.ctrlWarmth.value = String((Math.round((Math.random() * 0.8 - 0.4) * 20) / 20).toFixed(2));
  els.ctrlSeed.value = String(Math.floor(Math.random() * 2_000_000_000) + 1);

  for (const input of [els.ctrlEmotionIntensity, els.ctrlPitch, els.ctrlFormant, els.ctrlSpeed, els.ctrlWarmth]) {
    input.dispatchEvent(new Event("input"));
  }
  updateSummary();
}

els.btnRandomizeParams.addEventListener("click", randomizeVoiceSettings);

// ---------------- Voice Bank (Trained Voices) ----------------

async function loadVoices() {
  const data = await api("/api/voices");
  state.voices = data.voices || [];
  if (state.voices.length === 0) {
    state.selectedVoiceId = null;
  } else if (!state.voices.some((v) => v.id === state.selectedVoiceId)) {
    state.selectedVoiceId = state.voices[0].id;
  }
  if (state.editingVoiceId && !state.voices.some((v) => v.id === state.editingVoiceId)) {
    state.editingVoiceId = null;
  }
  renderVoiceBank();
  updateSummary();
}

function stopVoicePreview() {
  if (state.previewAudio) {
    state.previewAudio.pause();
    state.previewAudio.currentTime = 0;
    state.previewAudio = null;
  }
  state.previewVoiceId = null;
  for (const btn of els.voiceBankList.querySelectorAll("[data-preview-btn]")) {
    btn.textContent = "Preview";
  }
}

function renderVoiceBank(focusEditVoiceId = null, restoreEditBtnVoiceId = null) {
  els.voiceBankList.replaceChildren();
  els.voiceBankEmpty.hidden = state.voices.length > 0;

  for (const voice of state.voices) {
    const card = document.createElement("div");
    card.className = "voice-card";
    const isEditing = state.editingVoiceId === voice.id;

    const top = document.createElement("div");
    top.className = "voice-card-top";

    const durBadge = document.createElement("span");
    durBadge.className = "badge badge-muted";
    durBadge.textContent = `${voice.duration_sec}s`;

    if (isEditing) {
      const form = document.createElement("form");
      form.className = "voice-rename-form";
      form.noValidate = true;

      const inputId = `rename-voice-${voice.id}`;
      const errorId = `rename-error-${voice.id}`;
      const renameLabel = document.createElement("label");
      renameLabel.className = "visually-hidden";
      renameLabel.htmlFor = inputId;
      renameLabel.textContent = `Rename ${voice.name}`;

      const input = document.createElement("input");
      input.type = "text";
      input.id = inputId;
      input.name = "name";
      input.className = "voice-rename-input";
      input.value = voice.name;
      input.maxLength = 120;
      input.required = true;
      input.setAttribute("aria-invalid", "false");
      input.setAttribute("enterkeyhint", "done");

      const errorEl = document.createElement("span");
      errorEl.id = errorId;
      errorEl.className = "voice-rename-error";
      errorEl.hidden = true;

      const setRenameError = (msg) => {
        if (msg) {
          errorEl.textContent = msg;
          errorEl.hidden = false;
          input.setAttribute("aria-invalid", "true");
          input.setAttribute("aria-describedby", errorId);
        } else {
          errorEl.textContent = "";
          errorEl.hidden = true;
          input.setAttribute("aria-invalid", "false");
          input.removeAttribute("aria-describedby");
        }
      };

      const renameBtns = document.createElement("div");
      renameBtns.className = "voice-rename-actions";

      const saveBtn = document.createElement("button");
      saveBtn.type = "submit";
      saveBtn.className = "btn btn-primary btn-sm";
      saveBtn.textContent = "Save";

      const cancelBtn = document.createElement("button");
      cancelBtn.type = "button";
      cancelBtn.className = "btn btn-secondary btn-sm";
      cancelBtn.textContent = "Cancel";

      const cancelEdit = () => {
        state.editingVoiceId = null;
        renderVoiceBank(null, voice.id);
      };

      cancelBtn.addEventListener("click", cancelEdit);

      input.addEventListener("input", () => {
        setRenameError("");
      });

      input.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          e.preventDefault();
          cancelEdit();
          return;
        }
        if (e.key === "Enter") {
          e.preventDefault();
          if (e.isComposing || e.keyCode === 229) return;
          form.requestSubmit();
        }
      });

      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const newName = input.value.trim();
        if (!newName) {
          setRenameError("Voice name cannot be empty.");
          input.focus();
          showToast("Voice name cannot be empty.", true);
          return;
        }
        if (newName === voice.name) {
          cancelEdit();
          return;
        }
        saveBtn.disabled = true;
        cancelBtn.disabled = true;
        try {
          await api(`/api/voices/${encodeURIComponent(voice.id)}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: newName }),
          });
          state.editingVoiceId = null;
          showToast(`Renamed voice to "${newName}".`);
          await loadVoices();
        } catch (err) {
          saveBtn.disabled = false;
          cancelBtn.disabled = false;
          setRenameError(err.message);
          input.focus();
          showToast(err.message, true);
        }
      });

      renameBtns.append(saveBtn, cancelBtn);
      form.append(renameLabel, input, errorEl, renameBtns);
      top.append(form, durBadge);

      if (focusEditVoiceId === voice.id) {
        requestAnimationFrame(() => {
          input.focus();
          input.select();
        });
      }
    } else {
      const label = document.createElement("label");
      label.className = "voice-select-label";

      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "saved-voice";
      radio.value = voice.id;
      radio.checked = voice.id === state.selectedVoiceId;
      radio.addEventListener("change", () => {
        if (radio.checked) {
          state.selectedVoiceId = voice.id;
          updateSummary();
        }
      });

      const nameSpan = document.createElement("span");
      nameSpan.textContent = voice.name;
      label.append(radio, nameSpan);
      top.append(label, durBadge);
    }

    const meta = document.createElement("p");
    meta.className = "hint";
    meta.textContent = `${voice.sex} · ${voice.age.replace("_", " ")} · ${voice.sample_count || 1} sample(s)`;

    const actions = document.createElement("div");
    actions.className = "voice-card-actions";

    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    previewBtn.className = "btn btn-secondary btn-sm";
    previewBtn.dataset.previewBtn = voice.id;
    previewBtn.textContent = state.previewVoiceId === voice.id ? "Stop" : "Preview";
    previewBtn.addEventListener("click", () => {
      if (state.previewVoiceId === voice.id && state.previewAudio) {
        stopVoicePreview();
        return;
      }
      stopVoicePreview();
      const src = `/api/voices/${encodeURIComponent(voice.id)}/audio?t=${Date.now()}`;
      const audio = new Audio(src);
      state.previewAudio = audio;
      state.previewVoiceId = voice.id;
      previewBtn.textContent = "Stop";

      audio.addEventListener("ended", () => {
        if (state.previewAudio === audio) stopVoicePreview();
      });
      audio.addEventListener("error", () => {
        if (state.previewAudio === audio) stopVoicePreview();
        showToast(`Could not load audio preview for "${voice.name}".`, true);
      });
      audio.play().catch((err) => {
        if (state.previewAudio === audio) stopVoicePreview();
        showToast(err.message || "Audio playback failed.", true);
      });
    });

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "btn btn-secondary btn-sm";
    editBtn.dataset.editBtn = voice.id;
    editBtn.textContent = "Edit";
    editBtn.disabled = isEditing;
    editBtn.addEventListener("click", () => {
      state.editingVoiceId = voice.id;
      renderVoiceBank(voice.id);
    });
    if (restoreEditBtnVoiceId === voice.id) {
      requestAnimationFrame(() => editBtn.focus());
    }

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger btn-sm";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", async () => {
      if (state.previewVoiceId === voice.id) {
        stopVoicePreview();
      }
      if (state.editingVoiceId === voice.id) {
        state.editingVoiceId = null;
      }
      try {
        await api(`/api/voices/${encodeURIComponent(voice.id)}`, { method: "DELETE" });
        showToast(`Deleted voice profile "${voice.name}".`);
        await loadVoices();
      } catch (err) {
        showToast(err.message, true);
      }
    });

    actions.append(previewBtn, editBtn, delBtn);
    card.append(top, meta, actions);
    els.voiceBankList.appendChild(card);
  }
}

// ---------------- Microphone Recorder & Voice Trainer Dialog ----------------

function updateTrainingPrompt() {
  const prompts = state.catalog?.training_prompts || [];
  if (!prompts.length) return;
  els.trainingScriptText.textContent = prompts[state.promptIndex % prompts.length];
}

els.btnNextPrompt.addEventListener("click", () => {
  state.promptIndex += 1;
  updateTrainingPrompt();
});

function openTrainerDialog() {
  updateTrainingPrompt();
  renderRecordedTakes();
  els.trainerDialog.showModal();
}

els.openTrainerBtn.addEventListener("click", openTrainerDialog);
els.openTrainerHeaderBtn.addEventListener("click", openTrainerDialog);

function stopMicStream() {
  if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
    state.mediaRecorder.stop();
  }
  if (state.micStream) {
    state.micStream.getTracks().forEach((t) => t.stop());
    state.micStream = null;
  }
  clearInterval(state.micTimerId);
  cancelAnimationFrame(state.micAnimId);
  els.btnMicToggle.textContent = "Start Microphone Recording";
}

els.trainerDialog.addEventListener("close", () => {
  stopMicStream();
});

function drawMicMeter() {
  if (!state.micAnalyser) return;
  const ctx = els.micMeter.getContext("2d");
  const w = els.micMeter.width;
  const h = els.micMeter.height;
  const data = new Uint8Array(state.micAnalyser.frequencyBinCount);
  state.micAnalyser.getByteTimeDomainData(data);

  let sum = 0;
  for (let i = 0; i < data.length; i++) {
    const v = (data[i] - 128) / 128;
    sum += v * v;
  }
  const rms = Math.sqrt(sum / data.length);
  const level = Math.min(1, rms * 3.8);

  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--brand").trim() || "#0f6b4f";
  ctx.fillRect(0, 0, Math.round(w * level), h);

  if (state.mediaRecorder && state.mediaRecorder.state === "recording") {
    state.micAnimId = requestAnimationFrame(drawMicMeter);
  }
}

els.btnMicToggle.addEventListener("click", async () => {
  if (state.mediaRecorder && state.mediaRecorder.state === "recording") {
    stopMicStream();
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    state.micStream = stream;
    state.micChunks = [];

    const audioCtx = new AudioContext();
    const src = audioCtx.createMediaStreamSource(stream);
    const analyser = audioCtx.createAnalyser();
    analyser.fftSize = 512;
    src.connect(analyser);
    state.micAnalyser = analyser;

    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "audio/webm";
    const recorder = new MediaRecorder(stream, { mimeType });
    state.mediaRecorder = recorder;

    recorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) state.micChunks.push(ev.data);
    };

    recorder.onstop = () => {
      const elapsed = (Date.now() - state.micStartedAt) / 1000;
      const blob = new Blob(state.micChunks, { type: recorder.mimeType || "audio/webm" });
      if (blob.size > 500) {
        const url = URL.createObjectURL(blob);
        state.recordedTakes.push({
          blob,
          url,
          durationSec: Math.max(0.5, elapsed).toFixed(1),
          name: `mic_take_${state.recordedTakes.length + 1}.webm`,
        });
        if (!els.trainRefText.value.trim()) {
          els.trainRefText.value = els.trainingScriptText.textContent;
        }
        renderRecordedTakes();
      }
      audioCtx.close().catch(() => {});
      els.micStatus.textContent = "Recording saved below. You can record another take or train now.";
    };

    recorder.start(200);
    state.micStartedAt = Date.now();
    els.btnMicToggle.textContent = "Stop Recording";
    els.micStatus.textContent = "Recording… read the Amharic prompt above clearly.";
    els.micTimer.textContent = "00:00";

    state.micTimerId = setInterval(() => {
      const secs = Math.floor((Date.now() - state.micStartedAt) / 1000);
      els.micTimer.textContent = `00:${String(secs).padStart(2, "0")}`;
      if (secs >= 20) stopMicStream();
    }, 250);

    drawMicMeter();
  } catch (err) {
    els.micStatus.textContent = `Microphone unavailable: ${err.message}`;
  }
});

function renderRecordedTakes() {
  els.recordedClipsList.replaceChildren();
  state.recordedTakes.forEach((take, idx) => {
    const row = document.createElement("div");
    row.className = "recorded-clip-row";

    const label = document.createElement("span");
    label.textContent = `Take #${idx + 1} (${take.durationSec}s)`;

    const audio = document.createElement("audio");
    audio.controls = true;
    audio.src = take.url;
    audio.style.height = "32px";

    const rm = document.createElement("button");
    rm.type = "button";
    rm.className = "btn btn-danger btn-sm";
    rm.textContent = "Remove";
    rm.addEventListener("click", () => {
      URL.revokeObjectURL(take.url);
      state.recordedTakes.splice(idx, 1);
      renderRecordedTakes();
    });

    row.append(label, audio, rm);
    els.recordedClipsList.appendChild(row);
  });
}

els.trainerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const uploaded = Array.from(els.trainFiles.files || []);
  if (state.recordedTakes.length === 0 && uploaded.length === 0) {
    els.micStatus.textContent = "Please record with your microphone or choose at least one audio file first.";
    return;
  }

  const fd = new FormData();
  fd.append("name", els.trainName.value.trim() || "My Amharic Voice");
  fd.append("sex", els.trainSex.value);
  fd.append("age", els.trainAge.value);
  fd.append("ref_text", els.trainRefText.value.trim());
  for (const take of state.recordedTakes) {
    fd.append("files", take.blob, take.name);
  }
  for (const file of uploaded) {
    fd.append("files", file, file.name);
  }

  els.submitTrainerBtn.disabled = true;
  els.submitTrainerBtn.textContent = "Processing Voice…";

  try {
    const res = await api("/api/voices/train", { method: "POST", body: fd });
    const voice = res.voice;
    state.selectedVoiceId = voice.id;
    state.recordedTakes.forEach((t) => URL.revokeObjectURL(t.url));
    state.recordedTakes = [];
    els.trainerForm.reset();
    els.trainerDialog.close("saved");
    await loadVoices();
    // Switch to My Trained Voice tab automatically
    const cloneTab = els.tabs.find((t) => t.id === "tab-clone");
    if (cloneTab) selectTab(cloneTab);
    showToast(`Voice "${voice.name}" trained & ready (${voice.duration_sec}s sample).`);
  } catch (err) {
    els.micStatus.textContent = `Error: ${err.message}`;
  } finally {
    els.submitTrainerBtn.disabled = false;
    els.submitTrainerBtn.textContent = "Train & Save Voice Profile";
  }
});

// ---------------- Synthesis & Playback ----------------

async function runSynthesis(modeOverride = null) {
  const rawText = els.textInput.value.trim();
  if (!rawText) {
    showToast("Please enter or paste Amharic text first.", true);
    els.textInput.focus();
    return;
  }

  const mode = modeOverride || state.activeMode;
  if (mode === "clone" && !state.selectedVoiceId) {
    showToast("Select or train a custom voice first.", true);
    openTrainerDialog();
    return;
  }

  // If cloning on Edge or MMS (which don't support voice cloning), switch cleanly or warn
  let engine = state.selectedEngine;
  if (mode === "clone" && (engine === "edge-tts" || engine === "mms-amharic")) {
    engine = "omnivoice-amharic";
    state.selectedEngine = engine;
    syncEngineUI();
    showToast("Switched engine to OmniVoice Amharic for voice cloning.");
  }

  const seedRaw = els.ctrlSeed.value.trim();
  const payload = {
    text: rawText,
    normalize: els.optNormalize.checked,
    collapse_homophones: els.optCollapseHomophones.checked,
    engine,
    mode,
    voice_id: mode === "clone" ? state.selectedVoiceId : null,
    sex: state.selectedSex,
    age: state.selectedAge,
    emotion: mode === "clone" ? els.cloneEmotionSelect.value : state.selectedEmotion,
    emotion_intensity: Number(els.ctrlEmotionIntensity.value) / 100.0,
    pitch_shift: Number(els.ctrlPitch.value),
    formant_shift: Number(els.ctrlFormant.value),
    speed: mode === "clone" ? Number(els.cloneSpeed.value) : Number(els.ctrlSpeed.value),
    warmth: Number(els.ctrlWarmth.value),
    seed: mode === "random" ? null : (seedRaw ? Number(seedRaw) : null),
    num_steps: Number(els.ctrlSteps.value),
    guidance_scale: Number(els.ctrlCfg.value),
    edge_voice: els.ctrlEdgeVoice.value || "am-ET-MekdesNeural",
    apply_acoustic_shaping: mode === "clone" ? els.cloneShaping.checked : els.ctrlShaping.checked,
  };

  els.btnGenerate.disabled = true;
  els.btnRandomSpeak.disabled = true;
  els.genProgress.hidden = false;
  els.genProgressLabel.textContent = `Generating with ${engine}… (first run downloads model weights if not cached)`;

  try {
    const data = await api("/api/synthesize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const clip = data.clip;
    loadClipIntoPlayer(clip, true);
    await loadOutputs();
    await loadHealth();
    showToast(`Generated ${clip.duration_sec}s Amharic audio (${clip.voice_label}).`);
  } catch (err) {
    showToast(err.message, true);
  } finally {
    els.btnGenerate.disabled = false;
    els.btnRandomSpeak.disabled = false;
    els.genProgress.hidden = true;
  }
}

els.btnGenerate.addEventListener("click", () => runSynthesis());
els.btnRandomSpeak.addEventListener("click", () => {
  randomizeVoiceSettings();
  runSynthesis("random");
});

els.textInput.addEventListener("keydown", (e) => {
  if (!e.isComposing && e.ctrlKey && e.key === "Enter") {
    e.preventDefault();
    runSynthesis();
  }
});

// ---------------- Waveform Player & Export ----------------

function drawWaveform(peaks, progressRatio = 0) {
  const canvas = els.waveformCanvas;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const list = peaks && peaks.length ? peaks : new Array(64).fill(0.15);
  const barW = w / list.length;
  const style = getComputedStyle(document.documentElement);
  const brand = style.getPropertyValue("--brand").trim() || "#0f6b4f";
  const muted = style.getPropertyValue("--border").trim() || "#999";

  list.forEach((amp, i) => {
    const x = i * barW;
    const barH = Math.max(4, amp * (h - 10));
    const y = (h - barH) / 2;
    const ratio = i / list.length;
    ctx.fillStyle = ratio <= progressRatio ? brand : muted;
    ctx.fillRect(x + 1, y, Math.max(2, barW - 2), barH);
  });
}

function loadClipIntoPlayer(clip, autoPlay = false) {
  state.activeClip = clip;
  els.playerEmpty.hidden = true;
  els.playerActive.hidden = false;

  els.playerDurationBadge.textContent = `${clip.duration_sec}s`;
  els.playerVoiceLabel.textContent = clip.voice_label;
  els.playerEngineMeta.textContent = `${clip.engine_used} · ${clip.sample_rate} Hz · Seed #${clip.seed_used}`;
  els.detailSpokenText.textContent = clip.normalized_text || clip.text;
  els.detailSeed.textContent = String(clip.seed_used);
  els.detailInstruct.textContent = clip.instruct_used || "none";

  els.audioEl.src = `${clip.audio_url}?t=${Date.now()}`;
  els.audioEl.playbackRate = Number(els.playbackRate.value) || 1.0;
  els.audioSeek.value = "0";
  els.audioTime.textContent = `0:00 / ${formatTime(clip.duration_sec)}`;

  // Export links
  const base = `/api/outputs/${encodeURIComponent(clip.clip_id)}/export`;
  els.expWav.href = `${base}?format=wav`;
  els.expMp3.href = `${base}?format=mp3`;
  els.expOgg.href = `${base}?format=ogg`;
  els.expFlac.href = `${base}?format=flac`;
  els.expM4a.href = `${base}?format=m4a`;

  drawWaveform(clip.peaks, 0);

  if (autoPlay) {
    els.audioEl.play().catch(() => {});
  }
}

els.btnPlayPause.addEventListener("click", () => {
  if (!els.audioEl.src) return;
  if (els.audioEl.paused) {
    els.audioEl.play().catch((err) => showToast(err.message, true));
  } else {
    els.audioEl.pause();
  }
});

els.audioEl.addEventListener("play", () => {
  els.btnPlayPause.textContent = "Pause";
});

els.audioEl.addEventListener("pause", () => {
  els.btnPlayPause.textContent = "Play";
});

els.audioEl.addEventListener("ended", () => {
  els.btnPlayPause.textContent = "Play";
  drawWaveform(state.activeClip?.peaks, 0);
});

els.audioEl.addEventListener("timeupdate", () => {
  const dur = els.audioEl.duration || state.activeClip?.duration_sec || 0;
  const cur = els.audioEl.currentTime || 0;
  const pct = dur > 0 ? (cur / dur) * 100 : 0;
  els.audioSeek.value = String(pct);
  els.audioTime.textContent = `${formatTime(cur)} / ${formatTime(dur)}`;
  drawWaveform(state.activeClip?.peaks, dur > 0 ? cur / dur : 0);
});

els.audioSeek.addEventListener("input", () => {
  const dur = els.audioEl.duration || state.activeClip?.duration_sec || 0;
  if (dur > 0) {
    els.audioEl.currentTime = (Number(els.audioSeek.value) / 100) * dur;
  }
});

els.waveformCanvas.addEventListener("click", (e) => {
  const dur = els.audioEl.duration || state.activeClip?.duration_sec || 0;
  if (!dur) return;
  const rect = els.waveformCanvas.getBoundingClientRect();
  const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
  els.audioEl.currentTime = ratio * dur;
});

els.playbackRate.addEventListener("change", () => {
  els.audioEl.playbackRate = Number(els.playbackRate.value) || 1.0;
});

// Save generated voice into Voice Bank
els.btnSaveAsVoice.addEventListener("click", () => {
  if (!state.activeClip) return;
  els.saveVoiceName.value = `${state.activeClip.voice_label.split("·")[0].trim()} #${String(state.activeClip.seed_used).slice(-4)}`;
  els.saveVoiceDialog.showModal();
});

els.saveVoiceForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.activeClip) return;
  try {
    const res = await api("/api/voices/save-from-output", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        clip_id: state.activeClip.clip_id,
        name: els.saveVoiceName.value.trim() || "Saved Voice",
        sex: state.activeClip.sex || "androgynous",
        age: state.activeClip.age || "young_adult",
      }),
    });
    state.selectedVoiceId = res.voice.id;
    els.saveVoiceDialog.close("saved");
    await loadVoices();
    showToast(`Saved "${res.voice.name}" to My Trained Voice bank!`);
  } catch (err) {
    showToast(err.message, true);
  }
});

// ---------------- History ----------------

async function loadOutputs() {
  const data = await api("/api/outputs");
  state.outputs = data.outputs || [];
  renderHistory();
}

function renderHistory() {
  els.historyList.replaceChildren();
  els.historyEmpty.hidden = state.outputs.length > 0;

  for (const clip of state.outputs) {
    const li = document.createElement("li");
    li.className = "history-item";

    const top = document.createElement("div");
    top.className = "history-item-top";

    const title = document.createElement("strong");
    title.style.fontSize = "0.84rem";
    title.textContent = `${clip.voice_label} · ${clip.duration_sec}s`;

    const badge = document.createElement("span");
    badge.className = "badge badge-muted";
    badge.textContent = clip.engine_used;

    top.append(title, badge);

    const preview = document.createElement("p");
    preview.className = "history-text";
    preview.lang = "am";
    preview.textContent = clip.text;

    const actions = document.createElement("div");
    actions.className = "history-actions";

    const playBtn = document.createElement("button");
    playBtn.type = "button";
    playBtn.className = "btn btn-secondary btn-sm";
    playBtn.textContent = "Load & Play";
    playBtn.addEventListener("click", () => loadClipIntoPlayer(clip, true));

    const dlWav = document.createElement("a");
    dlWav.className = "btn btn-ghost btn-sm";
    dlWav.href = `/api/outputs/${encodeURIComponent(clip.clip_id)}/export?format=wav`;
    dlWav.textContent = "WAV";

    const dlMp3 = document.createElement("a");
    dlMp3.className = "btn btn-ghost btn-sm";
    dlMp3.href = `/api/outputs/${encodeURIComponent(clip.clip_id)}/export?format=mp3`;
    dlMp3.textContent = "MP3";

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger btn-sm";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", async () => {
      try {
        await api(`/api/outputs/${encodeURIComponent(clip.clip_id)}`, { method: "DELETE" });
        await loadOutputs();
      } catch (err) {
        showToast(err.message, true);
      }
    });

    actions.append(playBtn, dlWav, dlMp3, delBtn);
    li.append(top, preview, actions);
    els.historyList.appendChild(li);
  }
}

els.btnRefreshHistory.addEventListener("click", loadOutputs);

// ---------------- Engine Memory & Edge Voices ----------------

els.btnLoadAllEdge.addEventListener("click", async () => {
  els.btnLoadAllEdge.disabled = true;
  try {
    const data = await api("/api/edge-voices?locale=");
    populateEdgeVoices(data.voices || []);
    showToast(`Loaded ${data.voices?.length || 0} Microsoft Edge neural voices.`);
  } catch (err) {
    showToast(err.message, true);
  } finally {
    els.btnLoadAllEdge.disabled = false;
  }
});

els.btnPreloadModel.addEventListener("click", async () => {
  els.btnPreloadModel.disabled = true;
  showToast(`Loading ${state.selectedEngine} into memory…`);
  try {
    await api("/api/models/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ engine: state.selectedEngine }),
    });
    await loadHealth();
    showToast(`Model ${state.selectedEngine} is loaded and ready.`);
  } catch (err) {
    showToast(err.message, true);
  } finally {
    els.btnPreloadModel.disabled = false;
  }
});

els.btnUnloadModel.addEventListener("click", async () => {
  try {
    await api("/api/models/unload", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ engine: state.selectedEngine }),
    });
    await loadHealth();
    showToast("Freed GPU VRAM.");
  } catch (err) {
    showToast(err.message, true);
  }
});

// ---------------- Health & Boot ----------------

async function loadHealth() {
  try {
    const h = await api("/api/health");
    const gpuLabel = h.cuda_available ? `${h.gpu_name} (${h.vram_gb} GB VRAM)` : "CPU Mode";
    const loaded = h.loaded_models?.length ? ` · Loaded: ${h.loaded_models.join(", ")}` : "";
    els.hardwareText.textContent = `${gpuLabel}${loaded}`;
  } catch (_) {
    els.hardwareText.textContent = "Server disconnected";
  }
}

els.openSettingsBtn.addEventListener("click", () => {
  syncThemeUI();
  els.settingsDialog.showModal();
});

wireDialog(els.trainerDialog, [els.closeTrainerBtn, els.cancelTrainerBtn]);
wireDialog(els.saveVoiceDialog, [els.closeSaveVoiceBtn, els.cancelSaveVoiceBtn]);
wireDialog(els.settingsDialog, [els.closeSettingsBtn]);

async function boot() {
  syncThemeUI();
  updateTextStats();
  try {
    state.catalog = await api("/api/catalog");
    renderCatalog();
    await Promise.all([loadHealth(), loadVoices(), loadOutputs()]);
    if (state.outputs.length > 0) {
      loadClipIntoPlayer(state.outputs[0], false);
    }
  } catch (err) {
    showToast(`Failed to initialize studio: ${err.message}`, true);
  }
}

boot();
