// هستهٔ نمونهٔ اولیه — منبع اصلی داده همیشه آوانویسی (transliteration) است.
// خط پهلوی فقط خروجی نمایشی است: با فونت Mehraban روی کدپوینت‌های عربی رندر می‌شود.
// نگاشت از converter/mapping.json پروژهٔ کورپوس گرفته شده (مبدل v3).

export const SIGNS = [
  // { id, codepoints (Mehraban), translit: گزینه‌های آوانویسی این نشانه }
  { id: "aleph",   cp: [0x0627], translit: ["ʾ"] },
  { id: "beth",    cp: [0x0628], translit: ["b"] },
  { id: "tooth",   cp: [0x0639], translit: ["d", "g", "y"] },        // daleth-gimel-yodh: یک نشانه، سه حرف
  { id: "waw",     cp: [0x0631], translit: ["w", "r", "n", "ʿ"] },  // waw-nun-ayin-resh
  { id: "zayin",   cp: [0x0636], translit: ["z"] },
  { id: "kaph",    cp: [0x06a9], translit: ["k"] },
  { id: "lamedh",  cp: [0x0644], translit: ["l"] },
  { id: "mem",     cp: [0x0645], translit: ["m", "q"] },             // mem-qoph
  { id: "pe",      cp: [0x067e], translit: ["p", "f"] },
  { id: "sadhe",   cp: [0x0686], translit: ["c", "ṣ", "j"] },
  { id: "samekh",  cp: [0x062b], translit: ["s"] },
  { id: "taw",     cp: [0x062a], translit: ["t", "ṭ"] },
  { id: "oldkaph", cp: [0x0643], translit: ["γ"] },
  { id: "he",      cp: [0x0645, 0x0631], translit: ["h"] },          // <mem-qoph, short waw>
  { id: "shin",    cp: [0x0633, 0x0639, 0x0639], translit: ["š"] },  // <belly, tooth, tooth>
  { id: "x1",      cp: [0xf0000], translit: ["x"] },
  { id: "divider", cp: [0x003a], translit: [".", ","] },            // تقریب فونتی سه‌نقطهٔ مثلثی
];

const byTranslit = new Map();
for (const s of SIGNS) for (const t of s.translit) byTranslit.set(t, s);

// آوانویسی -> رشتهٔ نمایشی Mehraban (فقط نمایش؛ دادهٔ اصلی نیست)
export function renderPahlavi(translit) {
  let out = "";
  for (const ch of translit) {
    if (ch === " " || ch === "\n") { out += ch; continue; }
    const sign = byTranslit.get(ch);
    out += sign ? String.fromCodePoint(...sign.cp) : ch;
  }
  return out;
}

// آوانویسی -> دنبالهٔ نشانه‌ها (برای تست round-trip در سطح نشانه)
export function toSigns(translit) {
  const ids = [];
  for (const ch of translit) {
    if (ch === " ") { ids.push("space"); continue; }
    const sign = byTranslit.get(ch);
    ids.push(sign ? sign.id : "?" + ch);
  }
  return ids;
}

// مدل echo: جایگزین موقت مدل واقعی. ورودی و خروجی هر دو آوانویسی‌اند.
export function echoModel(translit) {
  return translit;
}

// ترانویسی (با مصوت) -> اسکلت همخوانی برای رندر پهلوی (تقریب نمایشی)
export function renderTranscription(t) {
  const skeleton = t.replace(/[aāeēiīoōuū]/g, "").replace(/č/g, "c").replace(/ǰ/g, "j").replace(/ž/g, "z").replace(/-/g, "");
  return renderPahlavi(skeleton);
}

// تولید پاسخ از مدل trigram جاسازی‌شده (MODEL در صفحه تعریف می‌شود)
export function generateReply(model, userText, rng = Math.random) {
  const words = userText.trim().split(/\s+/).filter(Boolean);
  let seq = ["<s>", "<s>"];
  // بذر از آخرین واژه‌های کاربر اگر در مدل باشند
  for (const w of words.slice(-2)) if (model.bi[w] || model.tri["<s> " + w]) seq.push(w);
  if (seq.length === 2) seq.push("ud");
  const pick = (cands) => {
    const total = cands.reduce((n, c) => n + c[1], 0);
    let r = rng() * total;
    for (const [w, c] of cands) { r -= c; if (r <= 0) return w; }
    return cands[cands.length - 1][0];
  };
  for (let i = 0; i < 16; i++) {
    const a = seq[seq.length - 2], b = seq[seq.length - 1];
    const cands = model.tri[a + " " + b] || model.bi[b] || model.uni;
    const w = pick(cands);
    if (w === "</s>") break;
    seq.push(w);
  }
  return seq.slice(2).join(" ");
}

// --- لغت‌نامه و کاوشگر کورپوس (۲۰۲۷-۰۱-۰۲) ---
// LEXICON.entries: [form, freq, skeleton, [parsig, titus, openampd]] مرتب بر اساس بسامد
// LEXICON.examples: form -> جمله‌های Pārsīg (با ذکر منبع در meta)
export function skeletonOf(form) {
  return form.replace(/[aāeēiīoōuū]/g, "").replace(/č/g, "c").replace(/ǰ/g, "j").replace(/ž/g, "z").replace(/-/g, "");
}

// جست‌وجوی لغت‌نامه: پیشوند ترانویسی، یا اسکلت همخوانی (مثل yzdn)، یا زیررشته
export function searchLexicon(lexicon, query, limit = 30) {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const scored = [];
  for (const e of lexicon.entries) {
    const [form, freq, skel] = e;
    let score = -1;
    if (form === q) score = 100;
    else if (form.startsWith(q)) score = 80;
    else if (skel === q) score = 70;
    else if (skel.startsWith(q)) score = 50;
    else if (form.includes(q)) score = 30;
    if (score >= 0) scored.push([score, freq, e]);
  }
  scored.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  return scored.slice(0, limit).map((s) => s[2]);
}

// پیشنهاد واژه هنگام تایپ: تکمیل پیشوند از لغت‌نامه، یا پیش‌بینی واژهٔ بعد از مدل
export function suggestWords(lexicon, model, text, limit = 6) {
  const endsSpace = /\s$/.test(text) || text === "";
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!endsSpace && words.length) {
    const prefix = words[words.length - 1].toLowerCase();
    return searchLexicon(lexicon, prefix, limit)
      .filter((e) => e[0] !== prefix)
      .map((e) => e[0]);
  }
  if (words.length && model) {
    const a = words[words.length - 2] || "<s>", b = words[words.length - 1];
    const cands = model.tri[a + " " + b] || model.bi[b] || [];
    return cands.map((c) => c[0]).filter((w) => w !== "</s>").slice(0, limit);
  }
  return [];
}

// concordance/KWIC: جمله‌های مثال یک صورت، با جداسازی بافت چپ/واژه/راست
export function kwic(lexicon, form) {
  return (lexicon.examples[form] || []).map((sent) => {
    const toks = sent.split(/\s+/);
    const i = toks.indexOf(form);
    if (i < 0) return { left: sent, word: "", right: "" };
    return { left: toks.slice(0, i).join(" "), word: form, right: toks.slice(i + 1).join(" ") };
  });
}
