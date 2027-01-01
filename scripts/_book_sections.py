"""Dump per-section digests from named chapter files inside an EPUB.

Usage: epub_sections.py <epub> <chars> <file1> [file2 ...]
Prints each heading followed by the first <chars> of its prose.
"""
import sys, zipfile, re, html, os

def clean(s):
    s = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = s.replace(' ', ' ').replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()

def dump(zpath, nchars, targets):
    z = zipfile.ZipFile(zpath)
    names = z.namelist()
    for t in targets:
        hit = [n for n in names if n.endswith(t)]
        if not hit:
            print(f"### NOT FOUND: {t}")
            continue
        raw = z.read(hit[0]).decode('utf-8', 'replace')
        body = re.search(r'<body[^>]*>([\s\S]*)</body>', raw)
        body = body.group(1) if body else raw
        # split on headings h1..h4
        parts = re.split(r'(<h[1-4][^>]*>[\s\S]*?</h[1-4]>)', body)
        print("\n" + "#" * 90)
        print("## FILE:", t)
        print("#" * 90)
        cur = "(front)"
        for p in parts:
            if re.match(r'^<h[1-4]', p):
                cur = clean(p)
                print(f"\n=== {cur}")
            else:
                txt = clean(p)
                if txt:
                    print(txt[:nchars])

dump(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
