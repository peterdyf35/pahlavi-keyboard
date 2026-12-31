#!/usr/bin/env python3
"""آموزش مدل زبانی واژه‌ای (trigram با backoff) روی آوانویسی/ترانویسی استخراج‌شدهٔ
Pārsīg Database (mpdb.parsigdatabase.com) — با ذکر منبع، طبق اجازهٔ کاربر.

خروجی: model.json (برای مرورگر) + گزارش perplexity روی held-out.
دادهٔ خام وارد این مخزن نمی‌شود؛ مسیر کورپوس با آرگومان داده می‌شود.
"""
import json, glob, re, math, random, collections, sys, pathlib

CORPUS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
    "~/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/extracted/raw").expanduser()
OUT = pathlib.Path(__file__).parent

def clean(t):
    t = re.sub(r"\([^)]*\)", " ", t)          # ارجاع‌های ویراستاری (Anklesaria, 1913…)
    t = re.sub(r"[\[\]{}<>*†‡§¶/\\|=+_~^]", " ", t)
    t = t.replace("…", " ").replace("...", " ")
    return t

def sentences():
    for f in sorted(glob.glob(str(CORPUS / "**/*.json"), recursive=True)):
        for p in json.load(open(f)):
            for s in p.get("Transcription") or []:
                t = clean(s.get("Section", ""))
                for sent in re.split(r"[.!?؟]", t):
                    toks = [w.strip(",;:«»\"'") for w in sent.split()]
                    toks = [w for w in toks if w and re.search(r"[a-zāēīōūšžčʾ]", w)]
                    if len(toks) >= 3:
                        yield toks

sents = list(sentences())
random.Random(42).shuffle(sents)
split = int(len(sents) * 0.9)
train, held = sents[:split], sents[split:]
print(f"sentences={len(sents)} train={len(train)} heldout={len(held)}")

uni, bi, tri = collections.Counter(), collections.Counter(), collections.Counter()
for s in train:
    seq = ["<s>", "<s>"] + s + ["</s>"]
    for i in range(2, len(seq)):
        uni[seq[i]] += 1; bi[(seq[i-1], seq[i])] += 1; tri[(seq[i-2], seq[i-1], seq[i])] += 1
vocab = {w for w, c in uni.items() if c >= 2}
V = len(vocab) + 1
print(f"vocab(>=2)={len(vocab)} tokens={sum(uni.values())}")

def prob(w, a, b):
    # interpolated backoff: trigram -> bigram -> unigram
    p3 = tri[(a, b, w)] / max(1, sum(c for (x, y, _), c in tri.items() if x == a and y == b)) if tri[(a, b, w)] else 0
    return p3

# نسخهٔ سریع با شمارنده‌های پیشوندی
tri_ctx, bi_ctx = collections.Counter(), collections.Counter()
for (a, b, w), c in tri.items(): tri_ctx[(a, b)] += c
for (a, w), c in bi.items(): bi_ctx[a] += c
N = sum(uni.values())

def prob2(w, a, b):
    p_tri = tri[(a, b, w)] / tri_ctx[(a, b)] if tri_ctx[(a, b)] else 0
    p_bi = bi[(b, w)] / bi_ctx[b] if bi_ctx[b] else 0
    p_uni = (uni[w] + 0.1) / (N + 0.1 * V)
    return 0.6 * p_tri + 0.3 * p_bi + 0.1 * p_uni

ll = n = 0
for s in held:
    seq = ["<s>", "<s>"] + s + ["</s>"]
    for i in range(2, len(seq)):
        ll += math.log(prob2(seq[i], seq[i-2], seq[i-1])); n += 1
ppl = math.exp(-ll / n)
print(f"heldout tokens={n} perplexity={ppl:.2f}")

# خروجی فشرده برای مرورگر: فقط ادامه‌های پرتکرار
def top(counter, ctx_len, k=8, min_c=2):
    out = collections.defaultdict(list)
    for key, c in counter.items():
        if c >= min_c:
            out[" ".join(key[:-1])].append([key[-1], c])
    return {ctx: sorted(v, key=lambda x: -x[1])[:k] for ctx, v in out.items()}

model = {
    "source": "Pārsīg Database (mpdb.parsigdatabase.com), extracted transliteration/transcription; attribution per user permission",
    "sentences": len(sents), "train_sentences": len(train),
    "vocab": len(vocab), "heldout_perplexity": round(ppl, 2),
    "tri": top(tri, 2), "bi": top(bi, 1),
    "uni": sorted([[w, c] for w, c in uni.items() if c >= 5 and w not in ("<s>", "</s>")],
                  key=lambda x: -x[1])[:200],
}
(OUT / "model.json").write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
print("model.json bytes:", (OUT / "model.json").stat().st_size)

# نمونهٔ تولید
rng = random.Random(7)
for seed in [["pad", "nām"], ["ud", "ān"], ["kē", "andar"]]:
    seq = ["<s>"] + seed
    for _ in range(14):
        a, b = seq[-2], seq[-1]
        cands = [(w, prob2(w, a, b)) for (x, y, w) in tri if x == a and y == b]
        if not cands: break
        w = rng.choices([c[0] for c in cands], weights=[c[1] for c in cands])[0]
        if w == "</s>": break
        seq.append(w)
    print("GEN:", " ".join(seq[1:]))
