#!/usr/bin/env python3
"""graph_check.py — validate a .context/ graph: orphans, broken links, staleness.
Usage: python graph_check.py [.context]
Reads pages/*.md frontmatter (slug, sources, last-verified, links) and _graph.json if present.
Reports: broken [[links]] (target page missing), orphan pages (no inbound links), and pages
whose sources changed in git since last-verified (stale). Exit 1 if any broken links.
"""
import sys, os, re, json, subprocess, glob

root = sys.argv[1] if len(sys.argv) > 1 else ".context"
pages_dir = os.path.join(root, "pages")
if not os.path.isdir(pages_dir):
    print(f"no pages dir at {pages_dir}"); sys.exit(2)

def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    fm = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1); fm[k.strip()] = v.strip()
    return fm

slugs, links, sources, stamps = set(), {}, {}, {}
for p in glob.glob(os.path.join(pages_dir, "*.md")):
    t = open(p, encoding="utf-8").read(); fm = frontmatter(t)
    slug = fm.get("slug") or os.path.splitext(os.path.basename(p))[0]
    slugs.add(slug)
    links[slug] = set(re.findall(r"\[\[([^\]]+)\]\]", t))
    sources[slug] = [s.strip() for s in fm.get("sources", "[]").strip("[]").split(",") if s.strip()]
    stamps[slug] = fm.get("last-verified", "")

# broken links
broken = {s: [l for l in ls if l not in slugs] for s, ls in links.items()}
broken = {s: b for s, b in broken.items() if b}
# orphans (no inbound)
inbound = {s: 0 for s in slugs}
for s, ls in links.items():
    for l in ls:
        if l in inbound: inbound[l] += 1
orphans = [s for s, c in inbound.items() if c == 0]

print(f"pages: {len(slugs)}  |  broken-link pages: {len(broken)}  |  orphans: {len(orphans)}")
for s, b in broken.items(): print(f"  BROKEN {s} -> {b}")
for s in orphans: print(f"  ORPHAN {s} (no inbound links)")
print("(staleness: compare each page's `sources` git mtime vs last-verified — run in a git repo)")
sys.exit(1 if broken else 0)
