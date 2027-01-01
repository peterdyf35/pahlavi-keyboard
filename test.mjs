// تست round-trip: آوانویسی -> نشانه‌ها -> رندر، و پایداری رندر.
// نکتهٔ صادقانه: برگشت نشانه->حرف یکتا نیست (دندان = d/g/y)، پس round-trip
// در سطح نشانه سنجیده می‌شود، نه حرف. دادهٔ ذخیره‌شده همیشه آوانویسی است.
import { SIGNS, renderPahlavi, toSigns, echoModel, searchLexicon, suggestWords, kwic, skeletonOf } from "./core.js";
import { readFileSync } from "node:fs";

const words = ["drwd", "mzdysn", "šʾh", "nʾm", "yzdʾn", "bwyt", "ʾwhrmzd", "dyn", "kʾr", "pws", "zydʾn", "ʾwd"];
let pass = 0, fail = 0;
for (const w of words) {
  const signs1 = toSigns(w);
  const rendered = renderPahlavi(w);
  // هر حرف باید نشانه داشته باشد (بدون ?)
  const noGap = signs1.every(s => !s.startsWith("?"));
  // رندر پایدار: رندر دوبارهٔ همان آوانویسی همان خروجی
  const stable = renderPahlavi(echoModel(w)) === rendered;
  // طول کدپوینت‌های رندر = مجموع طول نشانه‌ها
  const expectedLen = signs1.reduce((n, id) => n + (SIGNS.find(s => s.id === id)?.cp.length ?? 0), 0);
  const lenOk = [...rendered].length === expectedLen;
  const ok = noGap && stable && lenOk;
  console.log(`${ok ? "PASS" : "FAIL"}  ${w}  signs=[${signs1.join(",")}]`);
  ok ? pass++ : fail++;
}
// ابهام نشانه‌ها مستند شود
const tooth = SIGNS.find(s => s.id === "tooth");
console.log(`tooth ambiguity: ${tooth.translit.join("/")}`);
// لغت‌نامهٔ واقعی ساخته‌شده از Pārsīg + TITUS + OpenAMPD
const lex = JSON.parse(readFileSync(new URL("./db/lexicon.json", import.meta.url), "utf-8"));
const checks = [
  ["lexicon entries > 10000", lex.entries.length > 10000],
  ["skeleton yazdān=yzdn", skeletonOf("yazdān") === "yzdn"],
  ["search exact yazdān first", searchLexicon(lex, "yazdān")[0]?.[0] === "yazdān"],
  ["search skeleton yzdn finds yazdān", searchLexicon(lex, "yzdn").some(e => e[0] === "yazdān")],
  ["search prefix šah finds šāh", searchLexicon(lex, "šāh").some(e => e[0] === "šāh")],
  ["kwic yazdān has examples", kwic(lex, "yazdān").length > 0 && kwic(lex, "yazdān")[0].word === "yazdān"],
  ["suggest prefix yaz", suggestWords(lex, null, "pad yaz").some(w => w.startsWith("yaz"))],
  ["no editorial 'copyright' entry", !lex.entries.some(e => e[0] === "copyright")],
];
for (const [name, ok] of checks) { console.log(`${ok ? "PASS" : "FAIL"}  ${name}`); ok ? pass++ : fail++; }
console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
