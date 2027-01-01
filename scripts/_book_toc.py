"""Dump the navigation TOC of an EPUB, plus the spine file list."""
import sys, zipfile, re, os, html
from xml.etree import ElementTree as ET

def strip(s):
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s).strip()

def dump(path):
    print("=" * 100)
    print("FILE:", os.path.basename(path))
    print("=" * 100)
    z = zipfile.ZipFile(path)
    names = z.namelist()
    # find nav doc (epub3) or ncx (epub2)
    nav = [n for n in names if n.lower().endswith(('nav.xhtml', 'nav.html', 'toc.xhtml'))]
    ncx = [n for n in names if n.lower().endswith('.ncx')]
    done = False
    if nav:
        raw = z.read(nav[0]).decode('utf-8', 'replace')
        # extract the toc nav
        m = re.search(r'<nav[^>]*epub:type=["\']toc["\'][\s\S]*?</nav>', raw)
        if not m:
            m = re.search(r'<nav[^>]*>[\s\S]*?</nav>', raw)
        if m:
            seg = m.group(0)
            # walk li depth
            depth = 0
            for tok in re.finditer(r'<ol\b|</ol>|<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>|<span\b[^>]*>([\s\S]*?)</span>', seg):
                t = tok.group(0)
                if t.startswith('<ol'):
                    depth += 1
                elif t.startswith('</ol'):
                    depth -= 1
                elif t.startswith('<a'):
                    print("  " * max(0, depth - 1) + "- " + strip(tok.group(2)) + "   [" + tok.group(1) + "]")
                else:
                    print("  " * max(0, depth - 1) + "- " + strip(tok.group(3) or ''))
            done = True
    if not done and ncx:
        raw = z.read(ncx[0]).decode('utf-8', 'replace')
        for m in re.finditer(r'<navLabel>\s*<text>([\s\S]*?)</text>\s*</navLabel>\s*<content[^>]*src=["\']([^"\']+)["\']', raw):
            print("- " + strip(m.group(1)) + "   [" + m.group(2) + "]")
        done = True
    if not done:
        print("(no nav found)")
    print()
    print("--- SPINE/HTML FILES ---")
    for n in names:
        if n.lower().endswith(('.html', '.xhtml', '.htm')):
            print("   ", n, z.getinfo(n).file_size)
    print()

for p in sys.argv[1:]:
    dump(p)
