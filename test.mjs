// تست round-trip: آوانویسی -> نشانه‌ها -> رندر، و پایداری رندر.
// نکتهٔ صادقانه: برگشت نشانه->حرف یکتا نیست (دندان = d/g/y)، پس round-trip
// در سطح نشانه سنجیده می‌شود، نه حرف. دادهٔ ذخیره‌شده همیشه آوانویسی است.
import { SIGNS, renderPahlavi, toSigns, echoModel } from "./core.js";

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
console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
