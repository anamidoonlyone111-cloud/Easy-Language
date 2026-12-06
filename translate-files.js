/* ============================================================
   لُغتي — معالجة ملفات بدون إنترنت
   قارئ ZIP أصلي (docx) · قارئ PDF أصلي · كاتب ملفات (txt/docx)
   ============================================================ */
(function(global){
  'use strict';

  /* ---------- CRC32 ---------- */
  const CRC_TABLE = (() => {
    const t = new Uint32Array(256);
    for(let i = 0; i < 256; i++){
      let c = i;
      for(let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[i] = c >>> 0;
    }
    return t;
  })();
  function crc32(bytes){
    let c = 0xFFFFFFFF;
    for(let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }

  /* ---------- فك ضغط Deflate ---------- */
  async function inflateRaw(bytes){
    if(typeof DecompressionStream === 'undefined') throw new Error('no-inflate');
    const ds = new DecompressionStream('deflate-raw');
    const stream = new Blob([bytes]).stream().pipeThrough(ds);
    const buf = await new Response(stream).arrayBuffer();
    return new Uint8Array(buf);
  }

  /* ---------- قارئ ZIP ---------- */
  async function readZip(arrayBuffer){
    const view = new DataView(arrayBuffer);
    const u8 = new Uint8Array(arrayBuffer);
    const files = new Map();

    /* البحث عن نهاية السجل المركزي */
    let eocd = -1;
    for(let i = u8.length - 22; i >= 0 && i > u8.length - 66000; i--){
      if(view.getUint32(i, true) === 0x06054b50){ eocd = i; break; }
    }
    if(eocd < 0) throw new Error('zip-invalid');

    const count = view.getUint16(eocd + 10, true);
    let ptr = view.getUint32(eocd + 16, true);

    for(let n = 0; n < count; n++){
      if(view.getUint32(ptr, true) !== 0x02014b50) break;
      const method = view.getUint16(ptr + 10, true);
      const compSize = view.getUint32(ptr + 20, true);
      const nameLen = view.getUint16(ptr + 28, true);
      const extraLen = view.getUint16(ptr + 30, true);
      const commentLen = view.getUint16(ptr + 32, true);
      const localOffset = view.getUint32(ptr + 42, true);
      const name = new TextDecoder('utf-8').decode(u8.subarray(ptr + 46, ptr + 46 + nameLen));

      /* رأس الملف المحلي */
      const lNameLen = view.getUint16(localOffset + 26, true);
      const lExtraLen = view.getUint16(localOffset + 28, true);
      const dataStart = localOffset + 30 + lNameLen + lExtraLen;
      const raw = u8.subarray(dataStart, dataStart + compSize);

      files.set(name, { method, raw, getText: async () => {
        const bytes = method === 0 ? raw : await inflateRaw(raw);
        return new TextDecoder('utf-8').decode(bytes);
      }});

      ptr += 46 + nameLen + extraLen + commentLen;
    }
    return files;
  }

  /* ---------- كاتب ZIP (بدون ضغط) ---------- */
  function writeZip(entries){
    const enc = new TextEncoder();
    const chunks = [];
    const central = [];
    let offset = 0;

    entries.forEach(({ name, data }) => {
      const nameBytes = enc.encode(name);
      const body = typeof data === 'string' ? enc.encode(data) : data;
      const crc = crc32(body);

      const local = new Uint8Array(30 + nameBytes.length);
      const lv = new DataView(local.buffer);
      lv.setUint32(0, 0x04034b50, true);
      lv.setUint16(4, 20, true);
      lv.setUint16(6, 0, true);
      lv.setUint16(8, 0, true);
      lv.setUint16(10, 0, true);
      lv.setUint16(12, 0, true);
      lv.setUint32(14, crc, true);
      lv.setUint32(18, body.length, true);
      lv.setUint32(22, body.length, true);
      lv.setUint16(26, nameBytes.length, true);
      lv.setUint16(28, 0, true);
      local.set(nameBytes, 30);

      chunks.push(local, body);

      const cen = new Uint8Array(46 + nameBytes.length);
      const cv = new DataView(cen.buffer);
      cv.setUint32(0, 0x02014b50, true);
      cv.setUint16(4, 20, true);
      cv.setUint16(6, 20, true);
      cv.setUint16(8, 0, true);
      cv.setUint16(10, 0, true);
      cv.setUint16(12, 0, true);
      cv.setUint16(14, 0, true);
      cv.setUint32(16, crc, true);
      cv.setUint32(20, body.length, true);
      cv.setUint32(24, body.length, true);
      cv.setUint16(28, nameBytes.length, true);
      cv.setUint16(30, 0, true);
      cv.setUint16(32, 0, true);
      cv.setUint16(34, 0, true);
      cv.setUint16(36, 0, true);
      cv.setUint32(38, 0, true);
      cv.setUint32(42, offset, true);
      cen.set(nameBytes, 46);
      central.push(cen);

      offset += local.length + body.length;
    });

    const centralSize = central.reduce((a, c) => a + c.length, 0);
    const end = new Uint8Array(22);
    const ev = new DataView(end.buffer);
    ev.setUint32(0, 0x06054b50, true);
    ev.setUint16(8, entries.length, true);
    ev.setUint16(10, entries.length, true);
    ev.setUint32(12, centralSize, true);
    ev.setUint32(16, offset, true);

    return new Blob([...chunks, ...central, end], { type: 'application/zip' });
  }

  /* ---------- إزالة وسوم XML ---------- */
  function stripXml(xml){
    return String(xml)
      .replace(/<w:tab\b[^>]*\/>/g, '\t')
      .replace(/<w:br\b[^>]*\/>/g, '\n')
      .replace(/<\/w:p>/g, '\n')
      .replace(/<[^>]+>/g, '')
      .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
      .replace(/&quot;/g, '"').replace(/&apos;/g, "'")
      .replace(/[ \t]{2,}/g, ' ')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
  }

  /* ---------- DOCX بدون مكتبات ---------- */
  async function extractDocxNative(arrayBuffer){
    const files = await readZip(arrayBuffer);
    const doc = files.get('word/document.xml');
    if(!doc) throw new Error('docx-no-document');
    return stripXml(await doc.getText());
  }

  /* ---------- PDF: استخراج النص عبر فك ضغط التدفقات ---------- */
  async function extractPdfNative(arrayBuffer){
    const u8 = new Uint8Array(arrayBuffer);
    let latin = '';
    const CH = 0x8000;
    for(let i = 0; i < u8.length; i += CH){
      latin += String.fromCharCode.apply(null, u8.subarray(i, Math.min(i + CH, u8.length)));
    }

    const texts = [];
    const streamRe = /stream\r?\n?/g;
    let m;
    while((m = streamRe.exec(latin)) !== null){
      const start = m.index + m[0].length;
      const end = latin.indexOf('endstream', start);
      if(end < 0) continue;
      const head = latin.slice(Math.max(0, m.index - 400), m.index);
      const isFlate = /FlateDecode/.test(head);
      const rawStr = latin.slice(start, end);
      const bytes = new Uint8Array(rawStr.length);
      for(let i = 0; i < rawStr.length; i++) bytes[i] = rawStr.charCodeAt(i) & 0xFF;

      let decoded = null;
      if(isFlate){
        try{ decoded = await inflateRaw(bytes); }catch(e){ decoded = null; }
      } else {
        decoded = bytes;
      }
      if(decoded){
        const txt = new TextDecoder('latin1').decode(decoded);
        if(/\bTj\b|\bTJ\b/.test(txt)) texts.push(txt);
      }
      streamRe.lastIndex = end + 9;
    }

    if(!texts.length) throw new Error('pdf-no-text');

    /* استخراج النص من عمليات الرسم */
    const collected = [];
    texts.forEach(content => {
      /* (نص) Tj  و  [(نص) عدد (نص)] TJ */
      const tjRe = /\((?:\\.|[^\\()])*\)\s*Tj|\[(?:[^\]]*)\]\s*TJ|\bT\*|\bTd\b|\bTD\b/g;
      let tok;
      while((tok = tjRe.exec(content)) !== null){
        const raw = tok[0];
        if(/^\[/.test(raw)){
          const parts = raw.match(/\((?:\\.|[^\\()])*\)/g) || [];
          collected.push(parts.map(p => unescapePdf(p.slice(1, -1))).join(''));
        } else if(/Tj$/.test(raw)){
          collected.push(unescapePdf(raw.slice(1, raw.lastIndexOf(')'))));
        } else {
          collected.push(' ');
        }
      }
      collected.push('\n');
    });

    return collected.join('')
      .replace(/[ \t]{2,}/g, ' ')
      .replace(/\n{3,}/g, '\n\n')
      .replace(/\s+\./g, '.')
      .trim();
  }

  function unescapePdf(s){
    return String(s)
      .replace(/\\n/g, '\n').replace(/\\r/g, ' ').replace(/\\t/g, ' ')
      .replace(/\\([()\\])/g, '$1')
      .replace(/\\(\d{1,3})/g, (_, o) => String.fromCharCode(parseInt(o, 8)));
  }

  /* ---------- كاتب DOCX مع دعم اتجاه اللغة ---------- */
  function makeDocx(text, opts){
    const o = opts || {};
    const isRtl = !!o.rtl;
    const align = isRtl ? 'right' : 'left';
    const bidi = isRtl ? '<w:bidi/>' : '';
    const rtlRun = isRtl ? '<w:rtl/>' : '';
    const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

    const paragraphs = String(text).split(/\n+/).map(line => `
      <w:p>
        <w:pPr>
          <w:jc w:val="${align}"/>
          ${bidi}
          ${o.title ? '<w:spacing w:after="120"/>' : ''}
        </w:pPr>
        <w:r>
          <w:rPr>
            ${isRtl ? '<w:rtl/>' : ''}
            <w:sz w:val="${o.title ? 32 : 26}"/>
            <w:lang w:val="${o.lang || 'en-US'}" w:bidi="${isRtl ? (o.lang || 'ar-SA') : 'ar-SA'}"/>
          </w:rPr>
          <w:t xml:space="preserve">${esc(line)}</w:t>
        </w:r>
      </w:p>`).join('');

    const header = o.header ? `
      <w:p>
        <w:pPr><w:jc w:val="${align}"/>${bidi}</w:pPr>
        <w:r><w:rPr><w:b/>${rtlRun}<w:sz w:val="24"/><w:color w:val="2B5C4E"/></w:rPr>
        <w:t>${esc(o.header)}</w:t></w:r>
      </w:p>` : '';

    const documentXml = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:body>${header}${paragraphs}
<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/>${bidi}</w:sectPr>
</w:body></w:document>`;

    const contentTypes = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>`;

    const rels = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>`;

    return writeZip([
      { name: '[Content_Types].xml', data: contentTypes },
      { name: '_rels/.rels', data: rels },
      { name: 'word/document.xml', data: documentXml }
    ]);
  }

  /* ---------- تنزيل ملف ---------- */
  function download(blob, filename){
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1200);
  }

  function downloadText(text, filename, isRtl){
    const bom = '\uFEFF';
    const blob = new Blob([bom + text], { type: 'text/plain;charset=utf-8' });
    download(blob, filename);
  }

  global.LughatyFiles = {
    readZip, writeZip, crc32, inflateRaw,
    extractDocxNative, extractPdfNative,
    makeDocx, download, downloadText
  };
})(window);
