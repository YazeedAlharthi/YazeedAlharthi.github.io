#!/usr/bin/env python3
"""
Endodontic Archive - index builder.

Reads every PDF listed in a manifest (produced from the Google Drive folder),
extracts the text page by page (OCR fallback for scanned pages), works out the
citation "(Author/s, year)" for each paper from the course reference list, and
writes data/index.json which the search page loads.

Extracted text is cached in data/text_cache.json.gz so only new or changed PDFs
are processed on later runs.

Usage:
  python build_index.py --manifest manifest.json --pdf-dir pdfs --data-dir data
  python build_index.py --apps-script-url URL --data-dir data   (downloads itself)
"""
import argparse, base64, hashlib, gzip, json, os, re, shutil, subprocess, sys, tempfile, time, unicodedata
import urllib.request, urllib.parse

try:
    import pymupdf  # PyMuPDF >= 1.24
except ImportError:  # older name
    import fitz as pymupdf

# Files whose name contains one of these are treated as non-articles (not searchable).
NON_ARTICLE_PATTERNS = [r"articles?\s*list", r"schedule"]
REFERENCE_LIST_PATTERN = r"articles?\s*list"

# ----------------------------------------------------------------------------- text utils

def ckey(file_id):
    """Cache key: a hash of the Drive id, so the public repo never shows the file ids."""
    return hashlib.sha256(file_id.encode()).hexdigest()[:20]

def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))

def norm_key(s):
    return re.sub(r"[^a-z]", "", strip_accents(s).lower())

LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "­": "",
             "‐": "-", "‑": "-", "−": "-", " ": " "}

def clean_page(t):
    for a, b in LIGATURES.items():
        t = t.replace(a, b)
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ue000-\uf8ff\ufffd]", "", t)   # control / private-use glyphs
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)          # de-hyphenate line breaks
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n\n", t)
    return t.strip()

def ocr_page(page):
    if not shutil.which("tesseract"):
        return ""
    pix = page.get_pixmap(dpi=300)
    with tempfile.TemporaryDirectory() as d:
        img = os.path.join(d, "p.png")
        pix.save(img)
        try:
            out = subprocess.run(["tesseract", img, "stdout", "-l", "eng"], capture_output=True, text=True, timeout=180)
            return out.stdout
        except Exception:
            return ""

def readable(t):
    """False when the text layer is garbage (broken font encoding)."""
    words = re.findall(r"[A-Za-z]{3,}", t)
    if len(t) < 200:
        return True
    common = sum(1 for w in words if w.lower() in COMMON)
    return len(words) > 0 and sum(len(w) for w in words) / len(t) > 0.45 and common / max(1, len(words)) > 0.06

COMMON = set("the and of in to with was were for that this from are by as is on be or at which these patients teeth tooth root canal treatment study results".split())

def extract_pages(path):
    doc = pymupdf.open(path)
    pages = []
    for page in doc:
        t = page.get_text("text")
        if len(t.strip()) < 60 or not readable(t):
            o = ocr_page(page)
            if len(o.strip()) > len(t.strip()):
                t = o
        pages.append(clean_page(t))
    return pages

ABBREV = r"(?:et al|Fig|Figs|e\.g|i\.e|vs|No|Nos|approx|ca|Dr|Prof|Inc|Ltd|Vol|ed|eds|pp|cf|al|resp|St|Mr|Mrs|Ms|Jr|min|max|mo|yr|yrs|wk|wks|Tab|Eq|ref|refs|incl|sp|spp|var|ser|Ref)"

def split_sentences(text):
    text = re.sub(r"\s*\n\s*", " ", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    text = re.sub(r"\b([a-z]{2,})- (?!and\b|or\b|to\b|nor\b)([a-z]{2,})", r"\1\2", text)   # "attain- ment"
    # protect abbreviations and decimals
    prot = re.sub(r"\b(" + ABBREV + r")\.", lambda m: m.group(1) + "․", text)
    prot = re.sub(r"\b([A-Z])\.(?=\s?[A-Z]\.)", r"\1․", prot)       # initials like J. O.
    parts = re.split(r"(?<=[.!?])\s+(?=[\"“(\[]?[A-Z0-9])", prot)
    return [p.replace("․", ".").strip() for p in parts if p.strip()]

def good_sentence(s):
    if re.match(r"^(Volume|Vol\.?)\s*\d+\b", s) or re.search(r"\bVolume \d+,? Number \d+\b", s):
        return False   # journal running headers
    if len(s) < 35 or len(s) > 900:
        return False
    letters = sum(c.isalpha() for c in s)
    if letters / max(1, len(s)) < 0.62:
        return False
    words = re.findall(r"[A-Za-z]{2,}", s)
    if len(words) < 6:
        return False
    # OCR junk: too many very short or weird tokens
    toks = s.split()
    junk = sum(1 for w in toks if re.search(r"[\\~|{}]|[a-z][A-Z]{2,}", w))
    if junk / max(1, len(toks)) > 0.15:
        return False
    return True

REF_HEAD = re.compile(r"(?:^|\n)\s*(?:\d+\.?\s*)?(REFERENCES|References|Bibliography|BIBLIOGRAPHY|Literature cited|LITERATURE CITED|Literature Cited)\s*:?\s*(?:\n|$)")

def drop_reference_section(pages):
    """Remove the bibliography at the end of a paper (it pollutes search)."""
    total = sum(len(p) for p in pages)
    seen = 0
    for i, p in enumerate(pages):
        for m in REF_HEAD.finditer(p):
            pos = seen + m.start()
            if total and pos / total > 0.45:
                out = pages[:i] + [p[:m.start()]]
                return out + [""] * (len(pages) - len(out))
        seen += len(p)
    return pages

# ----------------------------------------------------------------------------- references list parsing

REF_START = re.compile(r"(?:(?<=\s)|^)(\d{1,2})\\?\.\s+(?=(?:(?:von|van|de|del|der|da|di|du|le|la|dos|das|ten|ter)\s+)?[A-ZÀ-Ž][A-Za-zÀ-ž'’\-]+(?:[ \-][A-Za-zÀ-ž'’\-]+){0,2}\s+(?:[A-Z]{1,4}\d?|[A-Z][a-z]?)\s*[,.])")

def parse_reference_list(text):
    """Return list of dicts {num, text} for each numbered reference."""
    flat = re.sub(r"\s+", " ", text)
    starts = [(m.start(), int(m.group(1)), m.end()) for m in REF_START.finditer(flat)]
    refs = []
    for i, (s, num, e) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(flat)
        chunk = flat[e:end].strip()
        # cut trailing section headings glued after the page-range / year
        m = re.search(r"^.*\d\)?\.?", chunk)
        if m and len(m.group(0)) > 30:
            chunk = m.group(0)
        refs.append({"num": num, "text": chunk[:600]})
    return refs

def parse_ref_fields(ref):
    t = ref.strip()
    m = re.match(r"^(.*?[A-Z]{1,4}\d?(?:\s+Jr)?)\.\s+(.*)$", t)
    if not m:
        return None
    authors_raw, rest = m.group(1), m.group(2)
    authors = [a.strip() for a in re.split(r",|;", authors_raw) if a.strip()]
    authors = [a for a in authors if not re.match(r"(?i)northwest|group|et al", a)]
    surnames = []
    for a in authors:
        a = re.sub(r"\s+[A-Z]{1,4}\d*$", "", a)       # drop initials
        a = re.sub(r"\s+Jr$", "", a)
        a = re.sub(r"\d+$", "", a).strip()
        if a:
            surnames.append(a)
    tm = re.match(r"^(.*?\.)\s+(.*)$", rest)
    title, journal = (tm.group(1), tm.group(2)) if tm else (rest, "")
    title = title.rstrip(".")
    journal_name = re.split(r"\.|\s(?:19|20)\d{2}\b|;", journal)[0]
    ym = re.search(r"\b(19\d{2}|20\d{2})\b(?=\s*(?:[A-Z][a-z]{2}\b|;|:|\(|\.|,|$))", journal) or \
         re.search(r"\b(19\d{2}|20\d{2})\b(?=\s*(?:[A-Z][a-z]{2}\b|;|:|\(|\.|,|$))", rest)
    return {"authors_full": ", ".join(authors), "surnames": surnames, "title": title,
            "journal": journal_name.strip(), "year": int(ym.group(1)) if ym else None, "ref": t}

def format_cite(surnames, year):
    s = [x for x in surnames if x]
    if not s:
        who = "Unknown"
    elif len(s) == 1:
        who = s[0]
    elif len(s) == 2:
        who = f"{s[0]} & {s[1]}"
    else:
        who = f"{s[0]} et al."
    return f"{who}, {year}" if year else who

# ----------------------------------------------------------------------------- file-name parsing

def parse_filename(name):
    base = re.sub(r"\.pdf$", "", name, flags=re.I).strip()
    num = None
    m = re.match(r"^\s*(\d+)\s*[-–_.)]\s*(.*)$", base)
    if m:
        num, base = int(m.group(1)), m.group(2)
    variant = None
    vm = re.search(r"\(\s*([A-Za-z0-9])\s*\)\s*$", base)
    if vm:
        variant, base = vm.group(1), base[:vm.start()].strip()
    ym = re.search(r"(19\d{2}|20\d{2})\s*$", base)
    year = int(ym.group(1)) if ym else None
    who = base[:ym.start()].strip() if ym else base
    names = [w.strip() for w in re.split(r"\s*&\s*|\s+and\s+", who) if w.strip()]
    return {"num": num, "year": year, "names": names, "variant": variant, "who": who}

def match_reference(fn, refs):
    if not fn["names"] or not fn["year"]:
        return None
    first = fn["names"][0]
    # "Gomes MS" -> surname "Gomes"; keep multiword surnames such as "von Arx", "Del Fabbro"
    first_sur = re.sub(r"\s+[A-Z]{1,3}$", "", first)
    key = norm_key(first_sur)
    cands = []
    for r in refs:
        f = r.get("fields")
        if not f or f["year"] != fn["year"] or not f["surnames"]:
            continue
        k0 = norm_key(f["surnames"][0])
        if k0 == key or (len(key) > 4 and (k0.startswith(key) or key.startswith(k0))):
            cands.append(r)
    if not cands and fn["num"] is not None:
        # file name year may differ by one (e-pub vs print year) - accept only if the list number agrees
        for r in refs:
            f = r.get("fields")
            if f and f["year"] and abs(f["year"] - fn["year"]) == 1 and r["num"] == fn["num"] and f["surnames"] \
                    and norm_key(f["surnames"][0]) == key:
                cands.append(r)
    if not cands:
        return None
    if len(cands) > 1 and fn["num"] is not None:
        same = [r for r in cands if r["num"] == fn["num"]]
        if same:
            cands = same
    if len(cands) > 1 and len(fn["names"]) > 1:
        k2 = norm_key(fn["names"][1])
        two = [r for r in cands if len(r["fields"]["surnames"]) > 1 and norm_key(r["fields"]["surnames"][1])[:5] == k2[:5]]
        if two:
            cands = two
    return cands[0]

def guess_title(pages):
    first = pages[0] if pages else ""
    lines = [l.strip() for l in first.split("\n") if l.strip()]
    best = ""
    for l in lines[:25]:
        if 25 < len(l) < 200 and not re.search(r"(?i)journal|vol\.|copyright|doi|issn|http|received|accepted|©|department|university", l):
            if sum(c.isalpha() for c in l) / len(l) > 0.75:
                best = l
                break
    return best

# ----------------------------------------------------------------------------- Apps Script download

def http_get_json(url, params):
    q = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(q, timeout=300) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))

def fetch_manifest(url, key):
    data = http_get_json(url, {"action": "list", "key": key})
    if "files" not in data:
        raise SystemExit(f"Apps Script list failed: {data}")
    return data["files"]

def fetch_pdf(url, key, file_id, dest):
    data = http_get_json(url, {"action": "file", "id": file_id, "key": key})
    if "data" not in data:
        raise RuntimeError(data.get("error", "download failed"))
    with open(dest, "wb") as f:
        f.write(base64.b64decode(data["data"]))

# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--pdf-dir", default="pdfs")
    ap.add_argument("--apps-script-url", default=os.environ.get("APPS_SCRIPT_URL", ""))
    ap.add_argument("--key", default=os.environ.get("APPS_SCRIPT_KEY", ""))
    ap.add_argument("--data-dir", default="data")
    args = ap.parse_args()

    os.makedirs(args.data_dir, exist_ok=True)
    os.makedirs(args.pdf_dir, exist_ok=True)
    cache_path = os.path.join(args.data_dir, "text_cache.json.gz")
    cache = {}
    if os.path.exists(cache_path):
        with gzip.open(cache_path, "rt", encoding="utf-8") as f:
            cache = json.load(f)

    if args.manifest:
        files = json.load(open(args.manifest, encoding="utf-8"))
    elif args.apps_script_url:
        files = fetch_manifest(args.apps_script_url, args.key)
    else:
        raise SystemExit("Give --manifest or --apps-script-url")

    overrides_path = os.path.join(args.data_dir, "metadata_overrides.json")
    overrides = json.load(open(overrides_path, encoding="utf-8")) if os.path.exists(overrides_path) else {}

    # 1. text extraction (cached by id + modified time)
    failed, changed = [], False
    for f in files:
        f["folder"] = re.sub(r"(?i)^week\s*(\d+)\s*$", r"Week \1", (f.get("folder") or "").strip())
        c = cache.get(ckey(f["id"]))
        if c and c.get("modified") == f.get("modified"):
            continue
        path = os.path.join(args.pdf_dir, f["id"] + ".pdf")
        try:
            if not os.path.exists(path):
                if not args.apps_script_url:
                    raise RuntimeError("PDF not available locally")
                print("download", f["name"], flush=True)
                fetch_pdf(args.apps_script_url, args.key, f["id"], path)
            print("extract ", f["name"], flush=True)
            pages = extract_pages(path)
            cache[ckey(f["id"])] = {"modified": f.get("modified"), "name": f["name"], "pages": pages}
            changed = True
        except Exception as e:
            print("FAILED  ", f["name"], e, file=sys.stderr, flush=True)
            failed.append({"name": f["name"], "error": str(e)[:200]})
    live = {ckey(f["id"]) for f in files}
    old_cache_ids = set(cache)
    cache = {k: v for k, v in cache.items() if k in live}
    if changed or set(cache) != old_cache_ids or not os.path.exists(cache_path):
        payload = json.dumps(cache, ensure_ascii=False, sort_keys=True).encode("utf-8")
        with open(cache_path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fh:
            fh.write(payload)

    # 2. reference list -> citations
    refs = []
    for f in files:
        if re.search(REFERENCE_LIST_PATTERN, f["name"], re.I) and ckey(f["id"]) in cache:
            refs += parse_reference_list("\n".join(cache[ckey(f["id"])]["pages"]))
    for r in refs:
        r["fields"] = parse_ref_fields(r["text"])

    docs, sents = [], []
    for f in sorted(files, key=lambda x: (x.get("folder", ""), x["name"])):
        name = f["name"]
        if any(re.search(p, f["name"], re.I) for p in NON_ARTICLE_PATTERNS):
            continue
        if ckey(f["id"]) not in cache:
            continue
        pages = cache[ckey(f["id"])]["pages"]
        fn = parse_filename(f["name"])
        r = match_reference(fn, refs)
        if r:
            fl = r["fields"]
            meta = {"cite": format_cite(fl["surnames"], fl["year"]), "authors": fl["authors_full"],
                    "year": fl["year"], "title": fl["title"], "journal": fl["journal"], "ref": fl["ref"], "matched": True}
        else:
            names = fn["names"] or ["Unknown"]
            meta = {"cite": format_cite(names, fn["year"]), "authors": " & ".join(names), "year": fn["year"],
                    "title": guess_title(pages), "journal": "", "ref": "", "matched": False}
        meta["variant"] = (fn["variant"] or "").lower()
        meta["num"] = fn["num"] or 0
        meta.update(overrides.get(f["id"], overrides.get(f["name"], {})))
        di = len(docs)
        body = drop_reference_section(pages)
        n = 0
        for pi, p in enumerate(body):
            for s in split_sentences(p):
                if good_sentence(s):
                    sents.append([di, pi + 1, s])
                    n += 1
        # public index: no Drive ids, no folder/week, no file names - only the citation data
        docs.append({"pages": len(pages), "n": n, **meta})

    # same "(Author, year)" for different papers -> 2010a, 2010b (file-name letter first, then list number)
    groups = {}
    for d in docs:
        groups.setdefault(d["cite"], []).append(d)
    for cite, group in groups.items():
        if len(group) > 1 and group[0].get("year"):
            group.sort(key=lambda d: (d["variant"] or "z", d["num"], d["title"]))
            for i, d in enumerate(group):
                d["cite"] = cite + "abcdefghijklmnopqrstuvwxyz"[i]
    for d in docs:
        d.pop("variant", None); d.pop("num", None)

    out = os.path.join(args.data_dir, "index.json")
    generated = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if os.path.exists(out):   # keep the old date (and file) when nothing changed
        try:
            old = json.load(open(out, encoding="utf-8"))
            if old.get("docs") == docs and old.get("sents") == sents and old.get("failed") == failed:
                generated = old.get("generated", generated)
        except Exception:
            pass
    index = {"generated": generated, "docs": docs, "sents": sents, "failed": failed}
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    unmatched = [d["title"] or d["cite"] for d in docs if not d["matched"]]
    print(f"\n{len(docs)} articles, {len(sents)} sentences -> {out} ({os.path.getsize(out)//1024} KB)")
    if unmatched:
        print("Citation from file name (not found in reference list):", *unmatched, sep="\n  ")
    if failed:
        print("Failed:", *[x['name'] for x in failed], sep="\n  ")

if __name__ == "__main__":
    main()
