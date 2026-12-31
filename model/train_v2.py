#!/usr/bin/env python3
"""آموزش مدل v2 روی مجموع دادهٔ آوانویسی/ترانویسی سایت‌های پژوهشی:
Pārsīg Database + TITUS (فرانکفورت) + OpenAMPD (برکلی).
دادهٔ خام در مخزن نیست؛ از کورپوس محلی خوانده می‌شود و منبع هر بخش ذکر می‌شود.
"""
import json, glob, re, math, random, collections, pathlib, html
import xml.etree.ElementTree as ET

ROOT = pathlib.Path("~/workspace/Sasanian_Middle_Persian_Corpus").expanduser()
OUT = pathlib.Path(__file__).parent
VOWEL = re.compile(r"[aāeēiīoōuū]")

def clean_tokens(t):
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"[\[\]{}<>*†‡§¶/\\|=+_~^]", " ", t)
    toks = [w.strip(",;:«»\"'") for w in t.split()]
    return [w for w in toks if w and re.search(r"[a-zāēīōūšžčǰʾ]", w)]

def split_sents(text):
    for sent in re.split(r"\.:\.|[.!?؟:]", text):
        toks = clean_tokens(sent)
        if len(toks) >= 3:
            yield toks

def parsig():
    for f in sorted(glob.glob(str(ROOT / "19_Parsig_Database/extracted/raw/**/*.json"), recursive=True)):
        for p in json.load(open(f)):
            for s in p.get("Transcription") or []:
                yield from split_sents(s.get("Section", ""))

def titus():
    # صفحات TITUS هم آوانویسی (هزوارش بزرگ) و هم ترانویسی دارند؛
    # جمله‌هایی را نگه می‌داریم که بیشتر واژه‌هایشان مصوت‌دار و کوچک‌اند.
    for f in sorted(glob.glob(str(ROOT / "05_TITUS/original/*.htm"))):
        t = open(f, encoding="utf-8", errors="ignore").read()
        t = re.sub(r"<script.*?</script>", " ", t, flags=re.S | re.I)
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
        t = re.sub(r"TITUS.*?Sentence:\s*\d+", " . ", t)
        for toks in split_sents(t):
            good = [w for w in toks if w == w.lower() and VOWEL.search(w)]
            if len(good) >= 3 and len(good) / len(toks) > 0.5:
                yield [w for w in toks if w == w.lower()]

def openampd():
    ns = {"tei": "http://www.tei-c.org/ns/1.0"}
    for f in sorted(glob.glob(str(ROOT / "03_OpenAMPD/original/*.xml"))):
        try:
            tree = ET.parse(f)
        except ET.ParseError:
            continue
        for div in tree.iter():
            if div.tag.endswith("}div") and div.get("type") == "transcription":
                text = " ".join(div.itertext())
                yield from split_sents(text)

def skz():
    import csv
    for r in csv.DictReader(open("/tmp/skz.tsv"), delimiter="\t"):
        t = r.get("Middle Persian transčription", "")
        if t.strip():
            yield from split_sents(t.replace("≺", "").replace("≻", ""))

sources = {}
for name, gen in [("parsig", parsig), ("titus", titus), ("openampd", openampd), ("skz", skz)]:
    sents = list(gen())
    sources[name] = sents
    print(name, "sentences", len(sents), "tokens", sum(len(s) for s in sents))

sents = [s for v in sources.values() for s in v]
random.Random(42).shuffle(sents)
split = int(len(sents) * 0.9)
train, held = sents[:split], sents[split:]
uni, bi, tri = collections.Counter(), collections.Counter(), collections.Counter()
for s in train:
    seq = ["<s>", "<s>"] + s + ["</s>"]
    for i in range(2, len(seq)):
        uni[seq[i]] += 1; bi[(seq[i-1], seq[i])] += 1; tri[(seq[i-2], seq[i-1], seq[i])] += 1
tri_ctx, bi_ctx = collections.Counter(), collections.Counter()
for (a, b, w), c in tri.items(): tri_ctx[(a, b)] += c
for (a, w), c in bi.items(): bi_ctx[a] += c
N = sum(uni.values()); V = len([w for w, c in uni.items() if c >= 2]) + 1

def prob(w, a, b):
    p_tri = tri[(a, b, w)] / tri_ctx[(a, b)] if tri_ctx[(a, b)] else 0
    p_bi = bi[(b, w)] / bi_ctx[b] if bi_ctx[b] else 0
    p_uni = (uni[w] + 0.1) / (N + 0.1 * V)
    return 0.6 * p_tri + 0.3 * p_bi + 0.1 * p_uni

ll = n = 0
for s in held:
    seq = ["<s>", "<s>"] + s + ["</s>"]
    for i in range(2, len(seq)):
        ll += math.log(prob(seq[i], seq[i-2], seq[i-1])); n += 1
ppl = math.exp(-ll / n)
print(f"TOTAL sentences={len(sents)} tokens={N} vocab={V} heldout_ppl={ppl:.2f}")

def top(counter, k=6, min_c=3):
    out = collections.defaultdict(list)
    for key, c in counter.items():
        if c >= min_c:
            out[" ".join(key[:-1])].append([key[-1], c])
    return {ctx: sorted(v, key=lambda x: -x[1])[:k] for ctx, v in out.items()}

model = {
    "source": "Pārsīg Database (parsigdatabase.com) + TITUS (titus.uni-frankfurt.de) + OpenAMPD (UC Berkeley) + ŠKZ inscription (github.com/farnoosh-shamsian/SKZ, CC BY-SA 4.0); attribution to each source",
    "sentences_by_source": {k: len(v) for k, v in sources.items()},
    "sentences": len(sents), "vocab": V, "heldout_perplexity": round(ppl, 2),
    "tri": top(tri), "bi": top(bi),
    "uni": sorted([[w, c] for w, c in uni.items() if c >= 5 and w not in ("<s>", "</s>")],
                  key=lambda x: -x[1])[:200],
}
(OUT / "model.json").write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
print("model.json bytes:", (OUT / "model.json").stat().st_size)
rng = random.Random(7)
for seed in [["pad", "nām"], ["ud", "ān"]]:
    seq = ["<s>"] + seed
    for _ in range(14):
        a, b = seq[-2], seq[-1]
        cands = [(w, prob(w, a, b)) for (x, y, w) in tri if x == a and y == b]
        if not cands: break
        w = rng.choices([c[0] for c in cands], weights=[c[1] for c in cands])[0]
        if w == "</s>": break
        seq.append(w)
    print("GEN:", " ".join(seq[1:]))
