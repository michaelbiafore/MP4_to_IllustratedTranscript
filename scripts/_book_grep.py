import sys, zipfile, re, html
pats = sys.argv[2:]
z = zipfile.ZipFile(sys.argv[1])
files = sorted(n for n in z.namelist() if n.endswith(('.xhtml','.html')))
for p in pats:
    print("\n" + "="*80)
    print("PATTERN:", p)
    print("="*80)
    hits = 0
    for n in files:
        raw = z.read(n).decode('utf-8','replace')
        txt = re.sub(r'<[^>]+>', ' ', raw)
        txt = re.sub(r'\s+', ' ', html.unescape(txt))
        for m in re.finditer(p, txt, re.I):
            a = max(0, m.start()-170); b = min(len(txt), m.end()+170)
            print(f"  [{n.split('/')[-1]}] ...{txt[a:b]}...")
            hits += 1
            if hits > 7: break
        if hits > 7: break
    if not hits: print("  (no hits)")
