# دیتابیس اختصاصی پروژه فارسی میانه

`pahlavi.db` — SQLite با FTS5، ساخته‌شده با `build_db.py` از کورپوس محلی
(دادهٔ خام منابع در مخزن نیست). `lexicon.json` خروجی فشردهٔ وب است که در صفحه جاسازی می‌شود.

## اسکیما (نسخهٔ ۱)
- `meta(key, value)` — نسخهٔ اسکیما، تاریخ ساخت، شمارش‌ها.
- `sources(id, name, url, license_note, sentences, tokens)` — منبع و لایسنس هر بخش.
- `passages(code, chapter_code, transcription, translation_fa, source_id)` — ۴٬۵۰۷ بند Pārsīg با ترانویسی و ترجمهٔ فارسی.
- `sentences(id, passage_code, text, token_count, source_id)` — جمله‌های Pārsīg.
- `sentences_fts` — FTS5 روی متن جمله‌ها.
- `lexicon(form, skeleton, freq_total, freq_parsig, freq_titus, freq_openampd, doc_freq, provenance)` — ۲۸٬۷۵۶ صورت واژه؛ `skeleton` اسکلت همخوانی برای جست‌وجوی بدون مصوت است.
- `lexicon_fts` — FTS5 روی صورت و اسکلت.
- `concordance(form, passage_code, sentence, source_id)` — مثال‌های متنی Pārsīg برای صورت‌های پرتکرار (KWIC).

## منابع و لایسنس
- Pārsīg Database (parsigdatabase.com): با ذکر منبع؛ متن بندها و مثال‌ها از این منبع است.
- TITUS (titus.uni-frankfurt.de) و OpenAMPD (UC Berkeley): فقط بسامد تجمیعی هر صورت وارد شده، نه متن خام جمله‌ها.
- واژه‌های ویراستاری/انگلیسی صفحات (از جمله متن کپی‌رایت TITUS) و حروف تکی ASCII فیلتر شده‌اند؛ به همین دلیل شمار جمله‌های این ساخت با مدل v3 یکی نیست.

## نمونه پرس‌وجو
```sql
SELECT form, freq_total, provenance FROM lexicon WHERE skeleton='yzdn';
SELECT text FROM sentences_fts WHERE sentences_fts MATCH 'yazdān' LIMIT 5;
SELECT sentence FROM concordance WHERE form='šāh';
```
