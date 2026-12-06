/* ============================================================
   لُغتي — صفحة الترجمة الاحترافية
   ============================================================ */
(function(){
  'use strict';

  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const ar = n => String(n).replace(/\d/g, d => '٠١٢٣٤٥٦٧٨٩'[d]);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  /* ---------- الحالة ---------- */
  const state = {
    from: localStorage.getItem('lughaty-tr-from') || 'ar',
    to:   localStorage.getItem('lughaty-tr-to')   || 'en',
    topic: 'greet',
    lastResult: null,
    outRate: 'normal'
  };

  const SPEEDS = { slow:.35, normal:.95, fast:1.35 };
  let accent = localStorage.getItem('lughaty-accent') === 'UK' ? 'UK' : 'US';

  /* ---------- تنبيه ---------- */
  let toastTimer;
  function notify(msg){
    const el = $('#toast');
    if(!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 2400);
  }

  /* ---------- النطق ---------- */
  function speak(text, langTag, rate){
    if(!text) return;
    if(!('speechSynthesis' in window)){ notify('النطق غير متاح في هذا المتصفح'); return; }
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = langTag;
    const voices = speechSynthesis.getVoices() || [];
    const base = String(langTag).slice(0,2).toLowerCase();
    const match = voices.find(v => (v.lang||'').toLowerCase() === langTag.toLowerCase())
      || voices.find(v => (v.lang||'').toLowerCase().startsWith(base))
      || voices.find(v => (v.lang||'').toLowerCase().startsWith('en'));
    if(match) u.voice = match;
    u.rate = Math.min(Math.max(rate || SPEEDS[state.outRate], .25), 2);
    u.pitch = 1;
    speechSynthesis.speak(u);
    pulse(u);
  }
  function pulse(){
    const btn = $('#speakOut');
    if(!btn) return;
    btn.classList.add('speaking');
    setTimeout(() => btn.classList.remove('speaking'), 900);
  }
  if('speechSynthesis' in window){
    speechSynthesis.onvoiceschanged = () => {};
  }

  /* ---------- قوائم اللغات ---------- */
  function langLabel(code){
    const l = TR_LANG_MAP[code];
    return `<b class="tr-badge" style="background:${l.color}">${l.badge}</b> ${l.name} <span class="tr-native">${l.native}</span>`;
  }

  function buildLangMenus(){
    const rows = TR_LANGS.map(l => `
      <button class="tr-menu-item ${state.from === l.code ? 'active' : ''}" data-pick-from="${l.code}" role="option">
        <b class="tr-badge" style="background:${l.color}">${l.badge}</b>
        <span class="tr-mi-name">${l.name}</span>
        <span class="tr-mi-native">${l.native}</span>
        <span class="tr-mi-flag">${l.flag}</span>
      </button>`).join('');
    $('#fromMenu').innerHTML = rows;
    $('#toMenu').innerHTML = TR_LANGS.map(l => `
      <button class="tr-menu-item ${state.to === l.code ? 'active' : ''}" data-pick-to="${l.code}" role="option">
        <b class="tr-badge" style="background:${l.color}">${l.badge}</b>
        <span class="tr-mi-name">${l.name}</span>
        <span class="tr-mi-native">${l.native}</span>
        <span class="tr-mi-flag">${l.flag}</span>
      </button>`).join('');
    $('#fromValue').innerHTML = langLabel(state.from);
    $('#toValue').innerHTML = langLabel(state.to);
    $('#fromTitle').textContent = TR_LANG_MAP[state.from].name;
    $('#toTitle').textContent = TR_LANG_MAP[state.to].name;
    const inp = $('#trInput');
    inp.dir = TR_LANG_MAP[state.from].dir;
    inp.placeholder = `اكتب النص بـ${TR_LANG_MAP[state.from].name}…`;
  }

  function toggleMenu(which, force){
    const menu = $('#' + which + 'Menu');
    const sel = $('#' + which + 'Select');
    const open = typeof force === 'boolean' ? force : !menu.classList.contains('open');
    $$('.tr-menu').forEach(m => m.classList.remove('open'));
    $$('.tr-select').forEach(s => s.setAttribute('aria-expanded','false'));
    if(open){
      menu.classList.add('open');
      sel.setAttribute('aria-expanded','true');
    }
  }

  /* ---------- الشبكة والاقتراحات ---------- */
  function renderTopicChips(){
    const box = $('#topicChips');
    if(!box) return;
    box.innerHTML = TR_TOPICS.map(t => `
      <button class="tr-topic ${state.topic === t.id ? 'active' : ''}" data-topic="${t.id}">
        <span>${t.icon}</span> ${t.ar}
      </button>`).join('');
  }

  function renderChips(){
    const grid = $('#chipGrid');
    if(!grid) return;
    const rows = TR_ROWS[state.topic] || {};
    grid.innerHTML = Object.entries(rows).map(([key, line]) => {
      const en = line.split('|')[0];
      return `<button class="tr-chip" data-say-chip="${esc(en)}">
        <span class="tr-chip-en" dir="ltr">${esc(en)}</span>
        <span class="tr-chip-ar">${esc(line.split('|')[1] || '')}</span>
      </button>`;
    }).join('');
  }

  function renderLangGrid(){
    const grid = $('#langGrid');
    if(!grid) return;
    grid.innerHTML = TR_LANGS.map(l => `
      <button class="tr-lang-card ${state.to === l.code ? 'active' : ''}" data-pick-to="${l.code}">
        <span class="trl-flag">${l.flag}</span>
        <span class="trl-body">
          <strong>${l.name}</strong>
          <small>${l.native}</small>
        </span>
        <span class="trl-badge" style="background:${l.color}">${l.badge}</span>
      </button>`).join('');
  }

  /* ---------- الترجمة (سحابية غير محدودة + محلية كاحتياطي) ---------- */
  let trSeq = 0;

  async function translate(opts){
    const o = opts || {};
    const text = $('#trInput').value.trim();
    if(!text){
      notify('اكتب نصاً أولاً');
      $('#trInput').focus();
      return;
    }
    const seq = ++trSeq;

    /* ١) المحرّك المحلي أولاً: فوري ودقيق للجمل المعروفة */
    let local = trTranslate(text, state.from, state.to);
    const localOut = local && (local.textMap ? local.textMap[state.to] : local.text);
    if(localOut){
      showOutput(localOut, local, text, { engine:'local' });
      state.lastResult = { ...local, text: localOut };
    } else {
      setOutputLoading();
    }

    if(o.history !== false) pushHistory(text, local);

    /* ٢) السحابة: تكمل وتغطي أي جملة حرة */
    if(!window.LughatyCloud) return;
    try{
      const cloud = await window.LughatyCloud.translateOnline(text, state.from, state.to);
      if(seq !== trSeq) return;                 /* تجاهل الردود القديمة */
      if(cloud && cloud.text){
        if(!localOut || normalizeForCompare(cloud.text) !== normalizeForCompare(localOut)){
          const res = { text: cloud.text, kind: localOut ? 'cloud-refined' : 'cloud', note: 'ترجمة آلية دقيقة' };
          showOutput(cloud.text, res, text, { engine: cloud.provider === 'google' ? 'السحابة' : 'السحابة' });
          state.lastResult = { ...res, text: cloud.text };
          if(o.history !== false) pushHistory(text, res);
        } else if(localOut){
          $('#outBadge').insertAdjacentHTML('beforeend', `<span class="tr-engine">✓ مؤكّدة سحابياً</span>`);
        }
      } else if(!localOut){
        showOutput('', { note:'لا يوجد اتصال بالإنترنت والجملة غير موجودة في القاموس المحلي. جرّب صياغة أخرى أو ارفع ملفاً عند توفر الشبكة.' }, text, { engine:'none' });
      }
    }catch(err){
      if(!localOut) notify('تعذّر الوصول لخدمة الترجمة — تحقق من الاتصال');
    }
  }

  function normalizeForCompare(s){
    return String(s || '').toLowerCase().replace(/[\s\p{P}]/gu, '');
  }

  function setOutputLoading(){
    $('#trOutput').innerHTML = `<div class="tr-loading">
      <span class="tr-dot"></span><span class="tr-dot"></span><span class="tr-dot"></span>
      <span>جاري ترجمة الجملة…</span>
    </div>`;
    $('#outBadge').innerHTML = '';
  }

  function showOutput(out, res, source, meta){
    const box = $('#trOutput');
    const lang = TR_LANG_MAP[state.to];
    if(!out){
      box.innerHTML = `<div class="tr-empty">
        <svg class="ic" aria-hidden="true"><use href="#ic-search"></use></svg>
        <strong>لم نجد ترجمة لهذه الجملة</strong>
        <p>${esc(res && res.note || 'جرّب جملة أقصر أو اختر من الجمل الجاهزة أدناه.')}</p>
      </div>`;
      $('#outBadge').textContent = '';
      return;
    }
    box.innerHTML = `<p class="tr-result" dir="${lang.dir}" lang="${lang.tag}">${esc(out)}</p>`;
    const kindText = res.kind === 'intent'   ? 'ترجمة بالمعنى'
      : res.kind === 'dictionary'            ? 'من القاموس'
      : res.kind === 'cloud'                 ? 'ترجمة آلية'
      : res.kind === 'cloud-refined'         ? 'ترجمة محسّنة'
      : 'ترجمة مركّبة';
    const engine = meta && meta.engine && meta.engine !== 'local' && meta.engine !== 'none'
      ? `<span class="tr-engine"><svg class="ic" aria-hidden="true"><use href="#ic-cloud"></use></svg> ${meta.engine}</span>` : '';
    $('#outBadge').innerHTML = `<span class="tr-kind">${kindText}</span>${engine}<span class="tr-langtag">${lang.badge} · ${lang.native}</span>`;
    state.lastResult = { ...res, text: out };
  }

  /* ---------- نفس الجملة بكل اللغات ---------- */
  const TR_ALL_SEED = 'Thank you';

  async function renderAllGrid(text){
    if(!text) text = $('#trInput').value.trim();
    if(!text) text = TR_ALL_SEED;

    /* محلي: نقبل النتائج الواثقة فقط (نية/قاموس)، والباقي نكمله سحابياً */
    const cellsLocal = TR_LANGS.map(l => {
      const r = trTranslate(text, state.from, l.code);
      const trusted = r && (r.kind === 'intent' || r.kind === 'dictionary');
      const out = trusted ? (r.textMap ? r.textMap[l.code] : r.text) : '';
      return { l, out };
    });
    paintAllGrid(cellsLocal);

    if(!window.LughatyCloud) return;
    const filled = await Promise.all(cellsLocal.map(async cell => {
      if(cell.out) return cell;
      const c = await window.LughatyCloud.translateOnline(text, state.from, cell.l.code);
      return c && c.text ? { l:cell.l, out:c.text } : cell;
    }));
    paintAllGrid(filled);
  }

  function paintAllGrid(cells){
    $('#allGrid').innerHTML = cells.map(({ l, out }) => `
      <div class="tr-all-cell ${out ? '' : 'miss'}">
        <div class="trlc-head">
          <span class="trlc-flag">${l.flag}</span>
          <strong>${l.name}</strong>
          ${out ? `<button class="trlc-speak" data-say-text="${esc(out)}" data-say-lang="${l.tag}" title="نطق"><svg class="ic" aria-hidden="true"><use href="#ic-speaker"></use></svg></button>` : ''}
        </div>
        <p class="trlc-text" dir="${l.dir}" lang="${l.tag}">${out ? esc(out) : '—'}</p>
      </div>`).join('');
  }

  /* ---------- السجل ---------- */
  let history = JSON.parse(localStorage.getItem('lughaty-tr-history') || '[]');
  function pushHistory(source, res){
    const out = res && res.textMap ? res.textMap[state.to] : (res && res.text);
    if(!out) return;
    history = [{ source, out, from: state.from, to: state.to, at: Date.now() }, ...history.filter(h => !(h.source === source && h.to === state.to))].slice(0, 8);
    localStorage.setItem('lughaty-tr-history', JSON.stringify(history));
    renderHistory();
  }
  function renderHistory(){
    const box = $('#historyList');
    if(!history.length){
      box.innerHTML = `<p class="tr-hist-empty">لا توجد ترجمات بعد — ابدأ بجملة واحدة.</p>`;
      return;
    }
    box.innerHTML = history.map(h => {
      const tl = TR_LANG_MAP[h.to];
      return `<button class="tr-hist-item" data-hist="${esc(h.source)}">
        <span class="trhi-from" dir="${TR_LANG_MAP[h.from].dir}">${esc(h.source)}</span>
        <span class="trhi-arrow">←</span>
        <span class="trhi-to" dir="${tl.dir}" lang="${tl.tag}">${esc(h.out)}</span>
        <span class="trhi-lang">${tl.flag} ${tl.badge}</span>
      </button>`;
    }).join('');
  }


  /* ==========================================================
     رفع ملف / صورة وترجمته
     ========================================================== */
  let currentFile = null;
  let lastFileResult = null;

  function setFileStatus(text, cls){
    const box = $('#trFileStatus');
    if(!box) return;
    box.className = 'tr-file-status ' + (cls || '');
    box.querySelector('.trf-text').textContent = text;
  }
  function setProgress(pct){
    const wrap = $('#trProgress');
    const bar = $('#trProgressBar');
    if(!wrap || !bar) return;
    if(pct == null){ wrap.hidden = true; bar.style.width = '0%'; return; }
    wrap.hidden = false;
    bar.style.width = Math.round(Math.max(0, Math.min(1, pct)) * 100) + '%';
  }

  function humanSize(bytes){
    if(bytes < 1024) return ar(bytes) + ' بايت';
    if(bytes < 1024 * 1024) return ar(Math.round(bytes / 1024)) + ' كيلوبايت';
    return ar((bytes / (1024 * 1024)).toFixed(1)) + ' ميجابايت';
  }

  function renderFilePreview(file){
    const box = $('#trFilePreview');
    const isImg = (file.type || '').startsWith('image/');
    if(isImg){
      const url = URL.createObjectURL(file);
      box.innerHTML = `<img src="${url}" alt="معاينة الملف" />`;
    } else {
      const isPdf = /pdf$/i.test(file.name) || file.type === 'application/pdf';
      box.innerHTML = `<svg class="ic" aria-hidden="true"><use href="#${isPdf ? 'ic-file' : 'ic-file'}"></use></svg>`;
    }
    $('#trFileMeta').innerHTML = `
      <strong>${esc(file.name)}</strong>
      <small>${humanSize(file.size)} · ${esc(file.type || 'ملف')}</small>`;
  }

  function showFilePanel(file){
    currentFile = file;
    $('#trDrop').hidden = true;
    $('#trFilePanel').hidden = false;
    $('#trFileResult').hidden = true;
    renderFilePreview(file);
    setFileStatus('جاهز للترجمة', 'ok');
    setProgress(null);
  }

  function resetFile(){
    currentFile = null;
    lastFileResult = null;
    const drop = $('#trDrop');
    drop.hidden = false;
    $('#trFilePanel').hidden = true;
    $('#trFileResult').hidden = true;
    $('#trFileResult').innerHTML = '';
    $('#trFileInput').value = '';
  }

  function handleFile(file){
    if(!file) return;
    if(file.size > 25 * 1024 * 1024){ notify('حجم الملف كبير — الحد ٢٥ ميجابايت'); return; }
    showFilePanel(file);
  }

  /* ترجمة نص طويل: نقسّمه جُملاً ونترجم كل جزء (سحابياً) ثم نجمع */
  async function translateLongText(text, from, to, onProgress){
    const sentences = text
      .split(/(?<=[.!?؟。])\s+|\n+/)
      .map(s => s.trim())
      .filter(s => s.length > 0);

    /* دمج الجُمل القصيرة في مقاطع < 450 حرفاً (حد خدمات الترجمة) */
    const chunks = [];
    let buf = '';
    for(const s of sentences){
      if((buf + ' ' + s).trim().length > 450 && buf){ chunks.push(buf.trim()); buf = s; }
      else buf = (buf ? buf + ' ' : '') + s;
    }
    if(buf.trim()) chunks.push(buf.trim());

    const outParts = [];
    let usedCloud = false;
    let realTranslation = false;
    for(let i = 0; i < chunks.length; i++){
      if(onProgress) onProgress(i / chunks.length);
      const chunk = chunks[i];
      let part = null;
      if(window.LughatyCloud){
        const c = await window.LughatyCloud.translateOnline(chunk, from, to);
        if(c && c.text){ part = c.text; usedCloud = true; }
      }
      if(!part){
        const local = trTranslate(chunk, from, to);
        const localOut = local && (local.textMap ? local.textMap[to] : local.text);
        if(localOut && local.kind !== 'composed'){ part = localOut; realTranslation = true; }
        else part = localOut || chunk;
      } else {
        realTranslation = true;
      }
      outParts.push(part);
    }
    if(onProgress) onProgress(1);
    return {
      text: outParts.join(' ').replace(/\s{2,}/g, ' ').trim(),
      engine: usedCloud ? 'cloud' : 'local',
      real: realTranslation
    };
  }

  /* كشف لغة النص المستخرج */
  function detectLangForText(text){
    const t = String(text || '');
    const arCount = (t.match(/[\u0600-\u06FF]/g) || []).length;
    const latCount = (t.match(/[A-Za-z]/g) || []).length;
    if(arCount > latCount * 1.2) return 'ar';
    if(latCount > 0) return 'en';
    return state.from;
  }

  async function translateFile(){
    if(!currentFile){ notify('اختر ملفاً أولاً'); return; }
    if(!window.LughatyCloud){ notify('محرّك الملفات غير محمّل'); return; }

    const btn = $('#trFileTranslate');
    btn.disabled = true;
    setFileStatus('نستخرج النص…', 'busy');
    setProgress(0.05);
    $('#trFileResult').hidden = true;

    try{
      const extracted = await window.LughatyCloud.extractFromFile(
        currentFile,
        state.from,
        {
          status: msg => setFileStatus(msg, 'busy'),
          progress: p => setProgress(0.06 + p * 0.4)
        }
      );

      let text = String(extracted.text || '').replace(/\s{3,}/g, '\n').trim();
      if(!text) throw new Error('empty');
      if(text.length > 12000) text = text.slice(0, 12000);

      /* ١) نضبط لغة المصدر تلقائياً حسب النص المستخرج */
      const detected = detectLangForText(text);
      let fromLang = detected;
      if(detected === fromLang && state.to === fromLang){
        state.to = fromLang === 'ar' ? 'en' : 'ar';
        renderLangGrid(); buildLangMenus();
      }
      const fromChanged = state.from !== fromLang;
      if(fromChanged && (fromLang === 'ar' || fromLang === 'en')){
        state.from = fromLang;
        manualFrom = true;
        buildLangMenus();
      }

      /* ٢) الترجمة: سحابية أولاً (دقيقة لأي نص) ثم محلية */
      setFileStatus('نترجم النص…', 'busy');
      setProgress(0.5);
      const res = await translateLongText(text, state.from, state.to, p => setProgress(0.5 + p * 0.45));

      const out = res.text;
      setProgress(1);
      setFileStatus(out ? 'تمّت الترجمة ✓' : 'تعذّرت الترجمة', out ? 'ok' : 'err');

      const langL = TR_LANG_MAP[state.to];
      const langF = TR_LANG_MAP[state.from];
      $('#trFileResult').hidden = false;
      $('#trFileResult').innerHTML = `
        <div class="trf-block">
          <h4>النص المستخرج · ${ar(text.split(/\s+/).filter(Boolean).length)} كلمة · ${langF.name}
            <button class="tr-tool" id="trFileUseText" title="استخدم في المحرّر"><svg class="ic" aria-hidden="true"><use href="#ic-copy"></use></svg></button>
          </h4>
          <p dir="auto">${esc(text)}</p>
        </div>
        <div class="trf-block trf-out">
          <h4>الترجمة إلى ${langL.name}
            ${out ? `<button class="tr-tool" id="trFileSpeak" data-say-text="${esc(out)}" data-say-lang="${langL.tag}" title="نطق"><svg class="ic" aria-hidden="true"><use href="#ic-speaker"></use></svg></button>` : ''}
          </h4>
          ${!res.real ? `<div class="trf-warn">
            <svg class="ic" aria-hidden="true"><use href="#ic-info"></use></svg>
            <span>لا يوجد اتصال بالإنترنت الآن، لذلك تعذّرت الترجمة الآلية. استخرجنا النص بنجاح — أعد المحاولة عند توفر الشبكة.</span>
          </div>` : ''}
          <p dir="${langL.dir}" lang="${langL.tag}">${out ? esc(out) : 'تعذّرت الترجمة — تحقّق من الاتصال أو جرّب لغة أخرى.'}</p>
        </div>
        <div class="trf-meta">
          <span>نوع الملف: ${esc(extracted.kind)}</span>
          ${extracted.confidence ? `<span>دقة قراءة الصورة: ${ar(Math.round(extracted.confidence))}٪</span>` : ''}
          <span>محرّك الترجمة: ${res.engine === 'cloud' ? 'سحابي' : 'محلي'}</span>
          <span>${langF.flag} ${langF.name} ← ${langL.flag} ${langL.name}</span>
        </div>
        <div class="trf-download">
          <span class="trf-dl-label">تحميل الترجمة</span>
          <div class="trf-dl-btns">
            <button class="trf-dl" data-dl="docx">
              <svg class="ic" aria-hidden="true"><use href="#ic-word"></use></svg>
              <span><strong>Word</strong><small>مستند .docx باتجاه ${langL.dir === 'rtl' ? 'صحيح' : 'يسار'}</small></span>
            </button>
            <button class="trf-dl" data-dl="txt">
              <svg class="ic" aria-hidden="true"><use href="#ic-text-file"></use></svg>
              <span><strong>نص</strong><small>ملف .txt بترميز UTF-8</small></span>
            </button>
            <button class="trf-dl" data-dl="copy">
              <svg class="ic" aria-hidden="true"><use href="#ic-copy"></use></svg>
              <span><strong>نسخ</strong><small>نسخ الترجمة</small></span>
            </button>
          </div>
          <small class="trf-dl-note">تُراعى اتجاه اللغة (${langL.dir === 'rtl' ? 'يمين ← يسار' : 'يسار ← يمين'}) عند فتح الملف.</small>
        </div>`;

      lastFileResult = { original: text, translated: out || '', real: res.real, filename: currentFile.name };
      $('#trInput').value = text.slice(0, 2000);
      $('#trInput').dir = langF.dir;
      updateCount();

    }catch(err){
      setProgress(null);
      const msg = {
        'too-large': 'الملف كبير جداً (الحد ٢٥ ميجابايت)',
        'ocr-empty': 'لم نتمكّن من قراءة نص واضح في الصورة — جرّب صورة أوضح أو أقرب',
        'unsupported': 'صيغة غير مدعومة',
        'legacy-office': 'ملفات Word/Excel القديمة غير مدعومة — احفظ الملف بصيغة docx',
        'empty': 'الملف لا يحتوي نصاً قابلاً للترجمة'
      }[err.message] || ('تعذّرت المعالجة: ' + err.message);
      setFileStatus(msg, 'err');
      notify(msg);
    }finally{
      btn.disabled = false;
    }
  }

  /* أحداث الملفات */
  function bindFileEvents(){
    const drop = $('#trDrop');
    const input = $('#trFileInput');
    if(!drop || !input) return;

    drop.addEventListener('click', () => input.click());
    drop.addEventListener('keydown', e => {
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); input.click(); }
    });
    input.addEventListener('change', e => handleFile(e.target.files && e.target.files[0]));

    ['dragenter','dragover'].forEach(ev => drop.addEventListener(ev, e => {
      e.preventDefault(); drop.classList.add('dragging');
    }));
    ['dragleave','drop'].forEach(ev => drop.addEventListener(ev, e => {
      e.preventDefault(); drop.classList.remove('dragging');
    }));
    drop.addEventListener('drop', e => {
      const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if(f) handleFile(f);
    });

    document.addEventListener('click', e => {
      if(e.target.closest('#trFileTranslate')){ translateFile(); return; }
      if(e.target.closest('#trFileReset')){ resetFile(); return; }
      if(e.target.closest('#trFileSpeak')){
        const b = e.target.closest('#trFileSpeak');
        speak(b.dataset.sayText, b.dataset.sayLang, SPEEDS[state.outRate]);
        return;
      }
      const dl = e.target.closest('[data-dl]');
      if(dl){ downloadFileResult(dl.dataset.dl); return; }
      if(e.target.closest('#trFileUseText')){
        const p = document.querySelector('#trFileResult .trf-block p');
        if(p){ $('#trInput').value = p.textContent; updateCount(); translate(); notify('نُقل النص إلى المحرّر'); }
      }
    });
  }


  /* ==========================================================
     الإدخال الصوتي: تكلّم ليُكتب الكلام ويُترجم
     ========================================================== */
  let recognition = null;
  let listening = false;
  let micBaseText = '';

  function getRecognition(){
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(!R) return null;
    const rec = new R();
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    return rec;
  }

  function micSupported(){
    return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  }

  function setMicUI(on){
    listening = on;
    const btn = $('#micBtn');
    const bar = $('#micBar');
    if(btn) btn.classList.toggle('listening', on);
    if(bar) bar.hidden = !on;
    if(bar && on) bar.classList.remove('err');
  }

  let silenceTimer = null;

  function startMic(){
    if(!micSupported()){
      notify('المتصفح لا يدعم الإدخال الصوتي — جرّب Chrome أو Edge');
      return;
    }
    if(listening){ stopMic(); return; }

    recognition = getRecognition();
    recognition.lang = TR_LANG_MAP[state.from].tag;
    micBaseText = $('#trInput').value;

    recognition.onstart = () => {
      setMicUI(true);
      $('#micText').textContent = 'أستمع إليك… تحدّث الآن';
      clearTimeout(silenceTimer);
      silenceTimer = setTimeout(() => { if(listening) stopMic(); }, 15000);
    };

    recognition.onresult = e => {
      clearTimeout(silenceTimer);
      silenceTimer = setTimeout(() => { if(listening) stopMic(); }, 9000);
      let finalText = '';
      let interim = '';
      for(let i = e.resultIndex; i < e.results.length; i++){
        const r = e.results[i];
        if(r.isFinal) finalText += r[0].transcript;
        else interim += r[0].transcript;
      }
      const input = $('#trInput');
      if(finalText){
        const clean = finalText.trim();
        /* لا نُضيف النص إن كان مكرراً بالفعل */
        if(clean && !micBaseText.trim().endsWith(clean)){
          micBaseText = (micBaseText ? micBaseText + ' ' : '') + clean;
          input.value = micBaseText;
        } else {
          input.value = micBaseText;
        }
        detectAndSync(input.value);
        updateCount();
        autoTranslate();
      } else if(interim){
        input.value = (micBaseText ? micBaseText + ' ' : '') + interim;
      }
      $('#micText').textContent = interim ? '… ' + interim.slice(-40) : 'أستمع إليك… تحدّث الآن';
      updateCount();
    };

    recognition.onerror = err => {
      const msg = err.error === 'not-allowed' ? 'لم يُسمح باستخدام الميكروفون — اسمح بالوصول من إعدادات المتصفح'
        : err.error === 'no-speech' ? 'لم نسمع صوتاً — جرّب مرة أخرى'
        : err.error === 'network' ? 'الإدخال الصوتي يحتاج اتصالاً بالإنترنت'
        : 'تعذّر تشغيل الميكروفون';
      const bar = $('#micBar');
      if(bar){ bar.classList.add('err'); $('#micText').textContent = msg; }
      notify(msg);
      setTimeout(() => { setMicUI(false); stopMic(true); }, 1600);
    };

    recognition.onend = () => {
      setMicUI(false);
      clearTimeout(silenceTimer);
      if($('#trInput').value.trim()) translate();
    };

    try{ recognition.start(); }
    catch(e){ notify('تعذّر بدء الميكروفون'); }
  }

  function stopMic(silent){
    listening = false;
    if(recognition){
      try{ recognition.onend = null; recognition.stop(); }catch(e){}
      recognition = null;
    }
    setMicUI(false);
    if(!silent && $('#trInput').value.trim()) translate();
  }

  function bindSpeech(){
    document.addEventListener('click', e => {
      if(e.target.closest('#micBtn')){ startMic(); return; }
      if(e.target.closest('#micStop')){ stopMic(); return; }
    });
    if(!micSupported()){
      const btn = $('#micBtn');
      if(btn){
        btn.classList.add('unsupported');
        btn.title = 'الإدخال الصوتي غير مدعوم في هذا المتصفح';
      }
    }
  }

  /* ==========================================================
     تحميل نتيجة الملف بصيغ متعددة مع مراعاة اتجاه اللغة
     ========================================================== */
  function downloadFileResult(format){
    if(!lastFileResult){ notify('ترجم ملفاً أولاً'); return; }
    const { original, translated, filename } = lastFileResult;
    const lang = TR_LANG_MAP[state.to];
    const isRtl = lang.dir === 'rtl';
    const base = String(filename || 'translation').replace(/\.[^.]+$/, '');
    const stamp = new Date().toISOString().slice(0, 10);

    if(format === 'txt'){
      const content = [
        `الترجمة إلى ${lang.name} (${lang.native})`,
        `التاريخ: ${stamp}`,
        '—'.repeat(30),
        translated,
        '',
        '—'.repeat(30),
        `النص الأصلي (${TR_LANG_MAP[state.from].name}):`,
        original
      ].join('\n');
      window.LughatyFiles.downloadText(content, `${base}-${lang.code}-${stamp}.txt`, isRtl);
      notify('تم تنزيل الملف النصي');
      return;
    }

    if(format === 'docx'){
      const body = `الترجمة إلى ${lang.name}\n\n${translated}\n\n\nالنص الأصلي:\n${original}`;
      const blob = window.LughatyFiles.makeDocx(body, {
        rtl: isRtl,
        lang: lang.tag,
        header: `${base} · ${lang.name}`
      });
      window.LughatyFiles.download(blob, `${base}-${lang.code}-${stamp}.docx`);
      notify('تم تنزيل مستند Word');
      return;
    }

    if(format === 'copy'){
      navigator.clipboard?.writeText(translated)
        .then(() => notify('تم نسخ الترجمة'))
        .catch(() => notify('تعذّر النسخ'));
    }
  }

  /* ---------- أحداث ---------- */
  document.addEventListener('click', e => {
    /* قوائم اللغات */
    if(e.target.closest('#fromSelect')){ e.stopPropagation(); toggleMenu('from'); return; }
    if(e.target.closest('#toSelect')){ e.stopPropagation(); toggleMenu('to'); return; }
    const pf = e.target.closest('[data-pick-from]');
    if(pf){
      state.from = pf.dataset.pickFrom; manualFrom = true;
      localStorage.setItem('lughaty-tr-from', state.from);
      $('#trInput').dir = TR_LANG_MAP[state.from].dir;
      buildLangMenus(); toggleMenu('from', false); autoTranslate(); return;
    }
    const pt = e.target.closest('[data-pick-to]');
    if(pt){
      state.to = pt.dataset.pickTo;
      localStorage.setItem('lughaty-tr-to', state.to);
      buildLangMenus(); renderLangGrid(); toggleMenu('to', false); autoTranslate();
      return;
    }
    if(!e.target.closest('.tr-lang-pick')){ toggleMenu('from', false); toggleMenu('to', false); }

    /* تبديل اللغتين */
    if(e.target.closest('#swapLangs')){
      const f = state.from;
      state.from = state.to; state.to = f;
      localStorage.setItem('lughaty-tr-from', state.from);
      localStorage.setItem('lughaty-tr-to', state.to);
      $('#trInput').value = '';
      $('#trOutput').innerHTML = `<p class="tr-placeholder">ستظهر الترجمة هنا فوراً…</p>`;
      $('#outBadge').textContent = '';
      buildLangMenus(); renderLangGrid();
      notify('تم تبديل اللغتين');
      return;
    }

    /* نطق الترجمة */
    if(e.target.closest('#speakOut')){
      const r = state.lastResult;
      const out = r && (r.textMap ? r.textMap[state.to] : r.text);
      if(out) speak(out, TR_LANG_MAP[state.to].tag, SPEEDS[state.outRate]);
      else notify('لا توجد ترجمة لنطقها');
      return;
    }
    const rateBtn = e.target.closest('[data-out-rate]');
    if(rateBtn){
      state.outRate = rateBtn.dataset.outRate;
      $$('#outSpeeds button').forEach(b => b.classList.toggle('active', b === rateBtn));
      const r = state.lastResult;
      const out = r && (r.textMap ? r.textMap[state.to] : r.text);
      if(out) speak(out, TR_LANG_MAP[state.to].tag, SPEEDS[state.outRate]);
      return;
    }
    const sayText = e.target.closest('[data-say-text]');
    if(sayText){
      speak(sayText.dataset.sayText, sayText.dataset.sayLang, SPEEDS[state.outRate]);
      return;
    }

    /* نسخ / حفظ / لصق / تفريغ */
    if(e.target.closest('#copyOut')){
      const r = state.lastResult;
      const out = r && (r.textMap ? r.textMap[state.to] : r.text);
      if(!out){ notify('لا توجد ترجمة لنسخها'); return; }
      navigator.clipboard?.writeText(out).then(() => notify('تم نسخ الترجمة')).catch(() => notify('تعذّر النسخ'));
      return;
    }
    if(e.target.closest('#saveOut')){
      const r = state.lastResult;
      const out = r && (r.textMap ? r.textMap[state.to] : r.text);
      if(!out){ notify('لا توجد ترجمة لحفظها'); return; }
      const saved = JSON.parse(localStorage.getItem('lughaty-tr-saved') || '[]');
      if(saved.some(s => s.out === out)){ notify('الترجمة محفوظة مسبقاً'); return; }
      saved.push({ source:$('#trInput').value.trim(), out, to:state.to });
      localStorage.setItem('lughaty-tr-saved', JSON.stringify(saved));
      notify('أضفنا الترجمة إلى المحفوظات');
      return;
    }
    if(e.target.closest('#clearText')){
      $('#trInput').value = '';
      $('#inputCount').textContent = '٠ حرفاً';
      $('#trOutput').innerHTML = `<p class="tr-placeholder">ستظهر الترجمة هنا فوراً…</p>`;
      $('#outBadge').textContent = '';
      $('#trInput').focus();
      return;
    }
    if(e.target.closest('#pasteText')){
      navigator.clipboard?.readText().then(t => {
        if(t){ $('#trInput').value = t; updateCount(); translate(); }
        else notify('الحافظة فارغة');
      }).catch(() => notify('تعذّر الوصول إلى الحافظة — الصق يدوياً'));
      return;
    }

    /* السجل */
    const hist = e.target.closest('[data-hist]');
    if(hist){
      $('#trInput').value = hist.dataset.hist;
      updateCount(); translate();
      return;
    }
    if(e.target.closest('#clearHistory')){
      history = [];
      localStorage.removeItem('lughaty-tr-history');
      renderHistory();
      notify('تم مسح السجل');
      return;
    }

    /* ترجمة */
    if(e.target.closest('#translateBtn')){ translate(); return; }

    /* اللهجة/المحفوظات في الهيدر */
    if(e.target.closest('#accentToggle')){
      accent = accent === 'US' ? 'UK' : 'US';
      localStorage.setItem('lughaty-accent', accent);
      document.documentElement.dataset.accent = accent;
      const f = document.querySelector('[data-accent-flag]');
      if(f) f.textContent = accent;
      notify(accent === 'US' ? 'اللهجة الأمريكية' : 'اللهجة البريطانية');
      return;
    }
    if(e.target.closest('#headerFav')){
      location.href = 'index.html#words';
      return;
    }
    if(e.target.closest('#menuButton')){
      document.querySelector('.main-nav').classList.toggle('open');
    }
  });

  /* كشف لغة النص تلقائياً لتوجيه الكتابة والترجمة */
  const AR_RE = /[\u0600-\u06FF]/;
  const LATIN_RE = /[A-Za-z]/;
  let manualFrom = false;

  function detectAndSync(text){
    const t = String(text || '');
    if(!t.trim()) return;
    const hasAr = AR_RE.test(t);
    const hasLatin = LATIN_RE.test(t);
    let detected = null;
    if(hasAr && !hasLatin) detected = 'ar';
    else if(hasLatin && !hasAr) detected = 'en';

    const inp = $('#trInput');
    if(hasAr && !hasLatin){ inp.dir = 'rtl'; }
    else if(hasLatin && !hasAr){ inp.dir = 'ltr'; }

    if(detected && !manualFrom && detected !== state.from && (state.from === 'ar' || state.from === 'en')){
      const prevFrom = state.from;
      state.from = detected;
      localStorage.setItem('lughaty-tr-from', state.from);
      /* لا نترك لغة الهدف مساوية للمصدر — نستخدم اللغة السابقة كهدف */
      if(state.to === state.from){
        state.to = prevFrom;
        localStorage.setItem('lughaty-tr-to', state.to);
        renderLangGrid();
      }
      buildLangMenus(); renderLangGrid();
      notify(state.from === 'ar' ? 'المصدر: العربية' : 'المصدر: الإنجليزية');
    }
  }

  function updateCount(){
    const v = $('#trInput').value;
    $('#inputCount').textContent = `${ar(v.length)} حرفاً · ${ar(v.trim() ? v.trim().split(/\s+/).length : 0)} كلمة`;
  }

  let autoTimer;
  let commitTimer;
  let typingNow = false;

  /* ترجمة أثناء الكتابة: تحدّث النتيجة فقط — دون تسجيلها في السجل */
  function autoTranslate(){
    clearTimeout(autoTimer);
    autoTimer = setTimeout(() => {
      if($('#trInput').value.trim()) translate({ history:false });
    }, 260);
  }

  /* حفظ الجملة في السجل بعد التوقّف عن الكتابة (٢ ثانية) */
  function commitHistory(){
    clearTimeout(commitTimer);
    commitTimer = setTimeout(() => {
      typingNow = false;
      const text = $('#trInput').value.trim();
      if(!text) return;
      const res = state.lastResult;
      if(!res || !res.text) return;
      if(res._committedFor === text) return;
      res._committedFor = text;
      pushHistory(text, res);
    }, 2000);
  }

  $('#trInput').addEventListener('input', () => {
    typingNow = true;
    detectAndSync($('#trInput').value);
    updateCount();
    autoTranslate();
    commitHistory();
  });

  /* عند مغادرة الخانة: نثبّت الجملة فوراً في السجل */
  $('#trInput').addEventListener('blur', () => {
    clearTimeout(commitTimer);
    const text = $('#trInput').value.trim();
    const res = state.lastResult;
    if(text && res && res.text && res._committedFor !== text){
      res._committedFor = text;
      pushHistory(text, res);
    }
  });
  $('#trInput').addEventListener('keydown', e => {
    if((e.ctrlKey || e.metaKey) && e.key === 'Enter'){ e.preventDefault(); translate(); }
  });

  document.addEventListener('keydown', e => {
    if(e.key === 'Escape'){ toggleMenu('from', false); toggleMenu('to', false); }
    if((e.key === 'Enter' || e.key === ' ') && e.target.id === 'fromSelect'){ e.preventDefault(); toggleMenu('from'); }
    if((e.key === 'Enter' || e.key === ' ') && e.target.id === 'toSelect'){ e.preventDefault(); toggleMenu('to'); }
  });

  /* ---------- التشغيل ---------- */
  document.documentElement.dataset.accent = accent;
  const flagEl = document.querySelector('[data-accent-flag]');
  if(flagEl) flagEl.textContent = accent;
  const favCount = document.querySelector('#favCount');
  if(favCount){
    const w = JSON.parse(localStorage.getItem('lughaty-saved') || '[]').length;
    favCount.textContent = ar(w);
  }
  buildLangMenus();
  renderTopicChips();
  renderChips();
  renderLangGrid();
  renderHistory();
  updateCount();
  bindFileEvents();
  bindSpeech();
})();
