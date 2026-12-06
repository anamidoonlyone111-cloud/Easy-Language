/* ============================================================
   لُغتي — طبقة الترجمة السحابية + استخراج النص من الملفات
   (تعمل عند توفر الإنترنت، وتعود للمحرّك المحلي عند الانقطاع)
   ============================================================ */
(function(global){
  'use strict';

  /* رموز اللغات في خدمات الترجمة */
  const CODE_MAP = {
    ar:'ar', en:'en', fr:'fr', es:'es', de:'de',
    tr:'tr', ur:'ur', id:'id', ru:'ru', zh:'zh-CN'
  };

  const cache = new Map();
  const key = (t, f, to) => `${f}|${to}|${t}`;

  /* ---------- طلب جوجل (بدون مفتاح) ---------- */
  async function viaGoogle(text, from, to, signal){
    const url = 'https://translate.googleapis.com/translate_a/single'
      + '?client=gtx&dt=t'
      + `&sl=${encodeURIComponent(from === 'auto' ? 'auto' : CODE_MAP[from] || from)}`
      + `&tl=${encodeURIComponent(CODE_MAP[to] || to)}`
      + `&q=${encodeURIComponent(text)}`;
    const res = await fetch(url, { signal });
    if(!res.ok) throw new Error('google-' + res.status);
    const data = await res.json();
    if(!Array.isArray(data) || !Array.isArray(data[0])) throw new Error('google-shape');
    const out = data[0].map(seg => (seg && seg[0]) || '').join('').trim();
    if(!out) throw new Error('google-empty');
    return { text: out, provider: 'google', detected: data[2] || null };
  }

  /* ---------- طلب MyMemory (احتياطي) ---------- */
  async function viaMyMemory(text, from, to, signal){
    const src = from === 'auto' ? 'en' : (CODE_MAP[from] || from);
    const dst = CODE_MAP[to] || to;
    const url = 'https://api.mymemory.translated.net/get'
      + `?q=${encodeURIComponent(text.slice(0, 480))}`
      + `&langpair=${encodeURIComponent(src + '|' + dst)}`;
    const res = await fetch(url, { signal });
    if(!res.ok) throw new Error('mm-' + res.status);
    const data = await res.json();
    const out = data && data.responseData && data.responseData.translatedText;
    if(!out || /^\s*$/.test(out)) throw new Error('mm-empty');
    if(/MYMEMORY WARNING|QUERY LENGTH LIMIT/i.test(out)) throw new Error('mm-limit');
    return { text: out.trim(), provider: 'mymemory', detected: null };
  }

  /* ---------- الواجهة الموحّدة ---------- */
  async function translateOnline(text, from, to, opts){
    const o = opts || {};
    const clean = String(text || '').trim();
    if(!clean) return null;
    const ck = key(clean, from, to);
    if(cache.has(ck)) return cache.get(ck);

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), o.timeout || 9000);
    const attempts = [viaGoogle, viaMyMemory];
    let lastErr = null;
    for(const fn of attempts){
      try{
        const out = await fn(clean, from, to, controller.signal);
        clearTimeout(timer);
        cache.set(ck, out);
        return out;
      }catch(err){ lastErr = err; }
    }
    clearTimeout(timer);
    if(lastErr) console.warn('[ترجمة] فشلت الخدمات:', lastErr.message);
    return null;
  }

  /* ---------- تحميل مكتبة خارجية عند الحاجة ---------- */
  const loadedScripts = {};
  function loadScript(src){
    if(loadedScripts[src]) return loadedScripts[src];
    loadedScripts[src] = new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = () => resolve(true);
      s.onerror = () => reject(new Error('load-failed:' + src));
      document.head.appendChild(s);
    });
    return loadedScripts[src];
  }

  /* ---------- قراءة الملفات النصية ---------- */
  function readAsText(file){
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || ''));
      r.onerror = () => reject(new Error('read-failed'));
      r.readAsText(file, 'utf-8');
    });
  }
  function readAsArrayBuffer(file){
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(r.result);
      r.onerror = () => reject(new Error('read-failed'));
      r.readAsArrayBuffer(file);
    });
  }
  function readAsDataURL(file){
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || ''));
      r.onerror = () => reject(new Error('read-failed'));
      r.readAsDataURL(file);
    });
  }

  /* ---------- إزالة وسوم XML/HWP ---------- */
  function stripXml(xml){
    return String(xml)
      .replace(/<w:p\b[^>]*>/g, '\n')
      .replace(/<w:br\b[^>]*\/>/g, '\n')
      .replace(/<[^>]+>/g, ' ')
      .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
      .replace(/&quot;/g, '"').replace(/&apos;/g, "'")
      .replace(/[ \t]{2,}/g, ' ')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
  }

  /* ---------- DOCX ---------- */
  async function extractDocx(file, onStatus){
    onStatus && onStatus('نقرأ مستند Word…');
    /* ١) قارئ ZIP أصلي — يعمل بدون إنترنت */
    try{
      const buf = await readAsArrayBuffer(file);
      const native = await global.LughatyFiles.extractDocxNative(buf);
      if(native && native.length > 5) return native;
    }catch(e){ /* ننتقل للاحتياطي */ }
    /* ٢) مكتبة JSZip كاحتياطي */
    try{
      await loadScript('https://cdn.jsdelivr.net/npm/jszip@3.10.1/dist/jszip.min.js');
      const buf = await readAsArrayBuffer(file);
      const zip = await global.JSZip.loadAsync(buf);
      const doc = zip.file('word/document.xml');
      if(!doc) throw new Error('no-document-xml');
      const xml = await doc.async('string');
      return stripXml(xml);
    }catch(err){
      /* محاولة بديلة: قراءة النص الخام */
      try{
        const txt = await readAsText(file);
        const clean = stripXml(txt);
        if(clean.length > 20) return clean;
      }catch(e){ /* تجاهل */ }
      throw new Error('docx-unsupported');
    }
  }

  /* ---------- PDF ---------- */
  async function extractPdf(file, onStatus){
    onStatus && onStatus('نقرأ ملف PDF…');
    /* ١) قارئ PDF أصلي — يعمل بدون إنترنت */
    try{
      const buf = await readAsArrayBuffer(file);
      const native = await global.LughatyFiles.extractPdfNative(buf);
      if(native && native.length > 10) return native;
    }catch(e){ /* ننتقل للاحتياطي */ }
    /* ٢) pdf.js كاحتياطي (للـ PDF المصوّر والنصوص المعقّدة) */
    await loadScript('https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.min.js');
    const pdfjs = global.pdfjsLib;
    if(!pdfjs) throw new Error('pdfjs-missing');
    pdfjs.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js';
    const buf = await readAsArrayBuffer(file);
    const pdf = await pdfjs.getDocument({ data: buf }).promise;
    const pages = Math.min(pdf.numPages, 12);
    let out = '';
    for(let i = 1; i <= pages; i++){
      onStatus && onStatus(`نقرأ صفحة ${i} من ${pages}…`);
      const page = await pdf.getPage(i);
      const content = await page.getTextContent();
      out += content.items.map(it => it.str).join(' ') + '\n\n';
    }
    return out.trim();
  }

  /* ---------- الصور: OCR ---------- */
  const TESS_LANG = {
    ar:'ara', en:'eng', fr:'fra', es:'spa', de:'deu',
    tr:'tur', ur:'urd', id:'ind', ru:'rus', zh:'chi_sim'
  };

  async function extractImage(file, sourceLang, onStatus, onProgress){
    onStatus && onStatus('نجهّز محرّك قراءة الصور…');
    await loadScript('https://cdn.jsdelivr.net/npm/tesseract.js@5.0.4/dist/tesseract.min.js');
    const T = global.Tesseract;
    if(!T) throw new Error('tesseract-missing');

    const primary = TESS_LANG[sourceLang] || 'eng';
    const langs = primary === 'eng' ? 'eng' : `${primary}+eng`;
    onStatus && onStatus('نقرأ النص من الصورة… (قد يستغرق لحظات)');

    const dataUrl = await readAsDataURL(file);
    const result = await T.recognize(dataUrl, langs, {
      logger: m => {
        if(onProgress && typeof m.progress === 'number') onProgress(m.progress, m.status);
      }
    });
    const text = (result && result.data && result.data.text || '').trim();
    if(!text) throw new Error('ocr-empty');
    const conf = result && result.data && result.data.confidence;
    return { text, confidence: conf };
  }

  /* ---------- الموزّع الرئيسي ---------- */
  async function extractFromFile(file, sourceLang, hooks){
    const h = hooks || {};
    const name = (file.name || '').toLowerCase();
    const type = file.type || '';
    const sizeMB = file.size / (1024 * 1024);

    if(sizeMB > 25) throw new Error('too-large');

    if(type.startsWith('image/') || /\.(png|jpe?g|webp|gif|bmp)$/.test(name)){
      const r = await extractImage(file, sourceLang, h.status, h.progress);
      return { text: r.text, kind: 'image', confidence: r.confidence };
    }
    if(/\.docx$/.test(name) || type.includes('wordprocessingml')){
      const text = await extractDocx(file, h.status);
      return { text, kind: 'docx' };
    }
    if(/\.pdf$/.test(name) || type === 'application/pdf'){
      const text = await extractPdf(file, h.status);
      return { text, kind: 'pdf' };
    }
    if(/\.(txt|md|csv|json|srt|vtt|rtf)$/.test(name) || type.startsWith('text/')){
      const text = await readAsText(file);
      return { text: String(text).replace(/\r\n/g, '\n').trim(), kind: 'text' };
    }
    if(/\.(doc|ppt|pptx|xls|xlsx)$/.test(name)){
      throw new Error('legacy-office');
    }
    /* محاولة أخيرة: نص خام */
    const text = await readAsText(file);
    const clean = String(text).replace(/[^\x20-\x7E\u0600-\u06FF\n\r\t]/g, ' ').trim();
    if(clean.length < 12) throw new Error('unsupported');
    return { text: clean.replace(/\s{2,}/g, ' '), kind: 'text' };
  }

  global.LughatyCloud = { translateOnline, extractFromFile, TESS_LANG, CODE_MAP };
})(window);
