#!/usr/bin/env python3
"""ساخت دیتابیس اختصاصی پروژه فارسی میانه + لغت‌نامهٔ استخراج‌شده.

منابع:
- Pārsīg Database (parsigdatabase.com): بندها با ترانویسی و ترجمهٔ فارسی؛
  استفاده با ذکر منبع (تأیید اهورا، ۳ دسامبر ۲۰۲۶). متن بندها در دیتابیس می‌آید.
- TITUS (titus.uni-frankfurt.de) و OpenAMPD (UC Berkeley): فقط شمارش تجمیعی
  بسامد هر صورت واژه وارد می‌شود، نه متن خام جمله‌ها (لایسنس بازاستفادهٔ
  متن خام روشن نیست؛ مثل model.json که فقط مدل تجمیعی است).
خروجی: db/pahlavi.db (SQLite + FTS5) و db/lexicon.json (برای وب).
دادهٔ خام در مخزن نیست؛ از کورپوس محلی خوانده می‌شود.
"""
import json, glob, re, collections, pathlib, html, sqlite3, datetime
import xml.etree.ElementTree as ET

ROOT = pathlib.Path("~/workspace/Sasanian_Middle_Persian_Corpus").expanduser()
OUT = pathlib.Path(__file__).parent
VOWEL = re.compile(r"[aāeēiīoōuū]")
# واژه‌های ویراستاری/انگلیسی صفحات TITUS و ارجاع‌های Pārsīg — مدخل لغت‌نامه نیستند
EDITORIAL = {"of","the","and","in","to","a","an","edition","vol","pp","p","chapter",
 "book","text","translation","see","cf","ibid","ed","eds","page","line","lines",
 "manuscript","ms","mss","version","introduction","notes","note","appendix",
 "any","may","by","this","form","parts","without","holder","copyright","permission",
 "prior","republished","document","was","is","part","from","with","for","on","at",
 "are","were","has","have","not","but","or","as","it","its","that","these","those",
 "all","also","first","second","third","section","paragraph","volume","series",
 "published","press","university","all-rights-reserved"}

def clean_tokens(t):
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"[\[\]{}<>*†‡§¶/\\|=+_~^]", " ", t)
    toks = [w.strip(",;:«»\"'") for w in t.split()]
    return [w for w in toks if w and w not in EDITORIAL and not re.fullmatch(r"[a-z]", w) and re.search(r"[a-zāēīōūšžčǰʾ]", w)]

def split_sents(text):
    for sent in re.split(r"\.:\.|[.!?؟:]", text):
        toks = clean_tokens(sent)
        if len(toks) >= 3:
            yield toks

def skeleton(form):
    s = VOWEL.sub("", form).replace("č", "c").replace("ǰ", "j").replace("ž", "z").replace("-", "")
    return s

# --- جمع‌آوری ---
passages = []          # (code, chapter, transcription, translation_fa)
parsig_sents = []      # (code, [tokens])
for f in sorted(glob.glob(str(ROOT / "19_Parsig_Database/extracted/raw/**/*.json"), recursive=True)):
    for p in json.load(open(f, encoding="utf-8")):
        tr = " ".join(s.get("Section", "") for s in p.get("Transcription") or [])
        fa = " ".join(s.get("Section", "") for s in p.get("Translation") or [])
        passages.append((p.get("Code", ""), p.get("ChapterCode", ""), tr.strip(), fa.strip()))
        for s in p.get("Transcription") or []:
            for toks in split_sents(s.get("Section", "")):
                parsig_sents.append((p.get("Code", ""), toks))

def titus_sents():
    for f in sorted(glob.glob(str(ROOT / "05_TITUS/original/*.htm"))):
        t = open(f, encoding="utf-8", errors="ignore").read()
        t = re.sub(r"<script.*?</script>", " ", t, flags=re.S | re.I)
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
        t = re.sub(r"TITUS.*?Sentence:\s*\d+", " . ", t)
        for toks in split_sents(t):
            good = [w for w in toks if w == w.lower() and VOWEL.search(w)]
            if len(good) >= 3 and len(good) / len(toks) > 0.5:
                yield [w for w in toks if w == w.lower()]

def openampd_sents():
    for f in sorted(glob.glob(str(ROOT / "03_OpenAMPD/original/*.xml"))):
        try:
            tree = ET.parse(f)
        except ET.ParseError:
            continue
        for div in tree.iter():
            if div.tag.endswith("}div") and div.get("type") == "transcription":
                yield from split_sents(" ".join(div.itertext()))

per_source = {
    "parsig": [t for _, t in parsig_sents],
    "titus": list(titus_sents()),
    "openampd": list(openampd_sents()),
}
for k, v in per_source.items():
    print(k, "sentences", len(v), "tokens", sum(len(s) for s in v))
print("parsig passages", len(passages))

freq = {k: collections.Counter(t for s in v for t in s) for k, v in per_source.items()}
docfreq = collections.Counter()
for v in per_source.values():
    for s in v:
        docfreq.update(set(s))
forms = set().union(*[set(c) for c in freq.values()])

# مثال‌ها فقط از Pārsīg: کوتاه‌ترین جمله‌های دربردارندهٔ هر صورت (تا ۳ تا)
examples = collections.defaultdict(list)
for code, toks in parsig_sents:
    if not (4 <= len(toks) <= 16):
        continue
    text = " ".join(toks)
    for w in set(toks):
        if len(examples[w]) < 3 and all(text != e[1] for e in examples[w]):
            examples[w].append((code, text))
for w in examples:
    examples[w].sort(key=lambda e: len(e[1]))

# --- SQLite ---
db_path = OUT / "pahlavi.db"
db_path.unlink(missing_ok=True)
con = sqlite3.connect(db_path)
con.executescript("""
PRAGMA journal_mode=DELETE;
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE sources(id TEXT PRIMARY KEY, name TEXT, url TEXT, license_note TEXT, sentences INTEGER, tokens INTEGER);
CREATE TABLE passages(code TEXT PRIMARY KEY, chapter_code TEXT, transcription TEXT, translation_fa TEXT, source_id TEXT REFERENCES sources(id));
CREATE TABLE sentences(id INTEGER PRIMARY KEY, passage_code TEXT, text TEXT, token_count INTEGER, source_id TEXT REFERENCES sources(id));
CREATE TABLE lexicon(form TEXT PRIMARY KEY, skeleton TEXT, freq_total INTEGER, freq_parsig INTEGER, freq_titus INTEGER, freq_openampd INTEGER, doc_freq INTEGER, provenance TEXT);
CREATE TABLE concordance(form TEXT REFERENCES lexicon(form), passage_code TEXT, sentence TEXT, source_id TEXT);
CREATE INDEX idx_lex_skeleton ON lexicon(skeleton);
CREATE INDEX idx_lex_freq ON lexicon(freq_total DESC);
CREATE INDEX idx_conc_form ON concordance(form);
CREATE VIRTUAL TABLE sentences_fts USING fts5(text, content='sentences', content_rowid='id');
CREATE VIRTUAL TABLE lexicon_fts USING fts5(form, skeleton);
""")
total_tokens = sum(sum(len(s) for s in v) for v in per_source.values())
meta = {
    "schema_version": "1",
    "built": datetime.date.today().isoformat(),
    "passages": str(len(passages)),
    "lexicon_forms": str(len(forms)),
    "tokens_counted": str(total_tokens),
    "note": "Transcription is the stored datum; Pahlavi script is display-only (Mehraban). TITUS/OpenAMPD contribute aggregate frequencies only, no raw sentences.",
}
con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
con.executemany("INSERT INTO sources VALUES (?,?,?,?,?,?)", [
    ("parsig", "Pārsīg Database", "https://parsigdatabase.com",
     "Use with attribution (confirmed by project owner, 2026-12-03)",
     len(per_source["parsig"]), sum(len(s) for s in per_source["parsig"])),
    ("titus", "TITUS, Goethe-Universität Frankfurt", "https://titus.uni-frankfurt.de",
     "Aggregate frequencies only; raw text not redistributed",
     len(per_source["titus"]), sum(len(s) for s in per_source["titus"])),
    ("openampd", "OpenAMPD, UC Berkeley", "https://github.com/UCB-Corpora/OpenAMPD",
     "CC BY-NC-SA; aggregate frequencies only in this build",
     len(per_source["openampd"]), sum(len(s) for s in per_source["openampd"])),
])
con.executemany("INSERT OR IGNORE INTO passages VALUES (?,?,?,?,'parsig')", passages)
con.executemany("INSERT INTO sentences(passage_code,text,token_count,source_id) VALUES (?,?,?,'parsig')",
                [(code, " ".join(toks), len(toks)) for code, toks in parsig_sents])
con.execute("INSERT INTO sentences_fts(rowid,text) SELECT id,text FROM sentences")

def provenance(w):
    parts = []
    if freq["parsig"][w]: parts.append(f"parsig:{freq['parsig'][w]}")
    if freq["titus"][w]: parts.append(f"titus:{freq['titus'][w]}")
    if freq["openampd"][w]: parts.append(f"openampd:{freq['openampd'][w]}")
    return ";".join(parts)

lex_rows = [(w, skeleton(w), sum(freq[k][w] for k in freq),
             freq["parsig"][w], freq["titus"][w], freq["openampd"][w],
             docfreq[w], provenance(w)) for w in forms]
con.executemany("INSERT INTO lexicon VALUES (?,?,?,?,?,?,?,?)", lex_rows)
con.executemany("INSERT INTO lexicon_fts(form,skeleton) VALUES (?,?)",
                [(w, skeleton(w)) for w in forms])
conc = [(w, code, text, "parsig") for w, exs in examples.items()
        if sum(freq[k][w] for k in freq) >= 3 for code, text in exs[:3]]
con.executemany("INSERT INTO concordance VALUES (?,?,?,?)", conc)
con.commit()
print("db rows: passages", len(passages), "sentences", len(parsig_sents),
      "lexicon", len(lex_rows), "concordance", len(conc))
# خودآزمایی مکانیکی
for q, label in [("SELECT count(*) FROM sentences_fts WHERE sentences_fts MATCH 'yazdān'", "fts yazdān"),
                 ("SELECT count(*) FROM lexicon WHERE skeleton='yzdn'", "skeleton yzdn"),
                 ("SELECT freq_total FROM lexicon WHERE form='ud'", "freq ud")]:
    print(label, con.execute(q).fetchone()[0])
con.close()
print("pahlavi.db bytes:", db_path.stat().st_size)

# --- خروجی وب: لغت‌نامهٔ فشرده (بسامد ≥۲) + مثال برای ۳۰۰۰ صورت پرتکرار ---
ranked = sorted(lex_rows, key=lambda r: -r[2])
web_entries = [[r[0], r[2], r[1], [r[3], r[4], r[5]]] for r in ranked if r[2] >= 2]
web_examples = {r[0]: [e[1][:180] for e in examples[r[0]][:2]]
                for r in ranked[:3000] if examples.get(r[0])}
web = {
    "meta": {"built": meta["built"], "forms_total": len(forms),
             "forms_web": len(web_entries), "passages": len(passages),
             "tokens_counted": total_tokens,
             "sources": {k: {"sentences": len(v), "tokens": sum(len(s) for s in v)}
                         for k, v in per_source.items()},
             "attribution": "Pārsīg Database (parsigdatabase.com) with attribution; TITUS (Frankfurt) and OpenAMPD (UC Berkeley) aggregate frequencies only."},
    "entries": web_entries,       # [form, freq, skeleton, [parsig, titus, openampd]]
    "examples": web_examples,     # form -> [Pārsīg sentences]
}
(OUT / "lexicon.json").write_text(json.dumps(web, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("lexicon.json bytes:", (OUT / "lexicon.json").stat().st_size,
      "entries", len(web_entries), "example_forms", len(web_examples))
print("top20:", [r[0] for r in ranked[:20]])
