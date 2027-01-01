import sys, re, zipfile, html
import fitz

def text_of(p):
    if p.lower().endswith(".epub"):
        z = zipfile.ZipFile(p); out = []
        for n in z.namelist():
            if n.endswith((".xhtml", ".html", ".htm")):
                t = re.sub(r'<[^>]+>', ' ', z.read(n).decode('utf-8', 'replace'))
                out.append(html.unescape(t))
        return re.sub(r'\s+', ' ', " ".join(out))
    d = fitz.open(p)
    return re.sub(r'\s+', ' ', " ".join(pg.get_text() for pg in d))

PATS = [r'latency budget', r'\b429\b', r'\b529\b', r'rate limit',
        r'overload', r'error budget', r'budget.{0,30}(across|stages|apportion)',
        r'p9[59]', r'retry|backoff', r'token']
for p in sys.argv[1:]:
    t = text_of(p)
    print("\n" + "=" * 76)
    print(p.split("/")[-1], f"  ({len(t):,} chars)")
    print("=" * 76)
    for pat in PATS:
        n = len(re.findall(pat, t, re.I))
        print(f"  {pat:42} {n:5}")
