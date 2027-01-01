#!/usr/bin/env python3
"""Check every row against a second, independent reading of the PDF.

build.py reads ruled table cells with pdfplumber. This reads word positions
with pdftotext (Poppler) and never looks at the ruled lines: a new row starts
where the gap between printed lines is wider than the spacing inside a cell.
It rebuilds every row, with the headings above it, and compares each cell,
ignoring spaces. It also compares the quota marks with the lists of codes
printed in Annex 2-A, Section C, and the quota table with the page text.
Exits 1 on any difference.
"""
import csv, html, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = next((ROOT / "source").glob("*.pdf"))
EU = (1405, 2954, [("code", 712, 775), ("sector", 641, 712), ("desc", 426, 641), ("rate", 311, 426), ("foot", 220, 311), ("cat", 148, 220), ("notes", 91, 148)])
NZ = (2956, 4012, [("code", 692, 764), ("desc", 314, 692), ("rate", 160, 314), ("cat", 91, 160)])
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
squash = lambda t: re.sub(r"\s+", "", t)
bad = 0


def fail(msg):
    global bad
    bad += 1
    if bad <= 40:
        print("FAIL", msg)


def run(first, last, *opts):
    return subprocess.run(["pdftotext", *opts, "-f", str(first), "-l", str(last), str(PDF), "-"], capture_output=True, text=True, check=True).stdout


def page_rows(page, cols):
    words = [(float(a), (float(b) + float(d)) / 2, -float(d), html.unescape(w), float(c) - float(a)) for a, b, c, d, w in WORD.findall(page)]
    words = [w for w in words if cols[-1][1] <= w[1] < cols[0][2] and not w[3].startswith("ELI:")]
    marks = [x for x, y, _, w, _ in words if w in ("2018)", "2017)")]  # last words of the heading row
    cut = max(x for x in marks if x < min(marks) + 60) + 5
    words = [w for w in words if w[0] > cut]
    size = max(w[4] for w in words)
    grid = []  # printed lines: full-size words share a position; subscripts and superscripts join the nearest line
    for w in sorted(w for w in words if w[4] > 0.85 * size):
        if not grid or w[0] - grid[-1][0] > 4:
            grid.append((w[0], []))
        grid[-1][1].append(w)
    for w in words:
        if w[4] <= 0.85 * size:
            mid = w[0] + w[4] / 2
            min(grid, key=lambda g: abs(g[0] + size / 2 - mid))[1].append(w)
    out, prev = [], None
    for x, line in grid:
        if prev is None or x - prev > 13:
            out.append({name: "" for name, *_ in cols})
        prev = x
        for _, y, _, w, _ in sorted(line, key=lambda w: w[2]):
            name = next(n for n, lo, hi in cols if lo <= y < hi)
            out[-1][name] = f"{out[-1][name]} {w}".strip()
    return out


def read(spec):
    first, last, cols = spec
    step = (last - first) // 4 + 1
    with ThreadPoolExecutor(4) as ex:
        parts = list(ex.map(lambda a: run(a, min(a + step - 1, last), "-bbox"), range(first, last + 1, step)))
    pages = [p for part in parts for p in part.split("<page ")[1:]]
    assert len(pages) == last - first + 1
    trail, out = {}, []
    for i, page in enumerate(pages):
        for r in page_rows(page, cols):
            code, desc = squash(r["code"]), r["desc"]
            if re.fullmatch(r"\d\d", code) or (not code and re.match(r"[IVX]+\. ", desc)):
                continue
            depth = len(re.match(r"-*", desc).group())
            trail = {k: v for k, v in trail.items() if k < depth} | {depth: desc[depth:].strip().rstrip(":")}
            if r["cat"]:
                out.append({**r, "code": re.sub(r"\D", "", code), "full": ">".join(trail[k] for k in sorted(trail)), "page": str(first + i)})
            elif r["rate"]:
                fail(f"page {first + i}: a rate with no category: {r}")
    return out


def compare(label, rows, got, fields):
    if len(rows) != len(got):
        fail(f"{label}: {len(rows)} built, {len(got)} read")
    for key, mine in fields:
        n = chars = 0
        for a, b in zip(rows, got):
            x, y = squash(a[key]), squash(b[mine])
            if key == "cn_code" and not y and a["note"].startswith("Code not printed"):
                y = x
            if key == "note" and a["note"].startswith("Code not printed"):
                x = ""
            if x != y:
                fail(f"{label} {a['page']} {a.get('cn_code') or a.get('tariff_code')} {key}: built {x[:90]!r}, read {y[:90]!r}")
            else:
                n, chars = n + 1, chars + len(x)
        print(f"{label} {key}: {n} of {len(rows)} cells match, {chars} characters")


eu, nz, quota = (list(csv.DictReader(open(ROOT / f"data/{n}.csv", encoding="utf-8"))) for n in ("eu-schedule", "nz-schedule", "eu-quotas"))
compare("EU", eu, read(EU), [("cn_code", "code"), ("sector", "sector"), ("description", "desc"), ("full_description", "full"), ("base_rate", "rate"),
                             ("rate_footnote", "foot"), ("category", "cat"), ("note", "notes"), ("page", "page")])
compare("NZ", nz, read(NZ), [("tariff_code", "code"), ("description", "desc"), ("full_description", "full"), ("base_rate", "rate"), ("category", "cat"), ("page", "page")])

text = re.sub(r"(?m)^(OJ L|EN|ELI|\d+/4012).*$", "", run(525, 537, "-layout"))
paras = {int(n): body for n, body in re.findall(r"TRQ-(\d) [^\n]*?tariff rate quota\n(.*?)(?=\n\s+\d\d\.\s+TRQ-|\n\s+SECTION D)", text, re.S)}
for n in range(1, 10):
    body = re.search(r"\(b\)\s+Point \(a\) applies(.*?)\n\s*\(c\)", paras[n], re.S).group(1)
    listed = [re.sub(r"\D", "", c) for c in re.findall(r"\b\d{4}(?:\.\d\d){0,2}", body.replace("1602.50,1", "1602.50,"))]
    listed = [c for c in listed if len(c) >= 4]
    want = {r["cn_code"] for r in eu if any(r["cn_code"].startswith(c) for c in listed)}
    have = {r["cn_code"] for r in eu if f"TRQ-{n}" in r["quota"]}
    empty = [c for c in listed if not any(r["cn_code"].startswith(c) for r in eu)]
    if want != have or empty:
        fail(f"TRQ-{n}: marks differ from the printed list: {sorted(want ^ have)} {empty}")
    else:
        print(f"TRQ-{n}: {len(have)} codes match the printed list")
    table = re.split(r"\n\s*\(b\)", paras[n])[0]
    printed = [(y, re.sub(r"\D", "", q), squash(d)) for y, q, d in re.findall(r"Year (\d)(?: \(Entry into force\))?\s+([\d ]+) MT\s+(.+)", table)]
    printed = printed or [("0", re.sub(r"\D", "", re.search(r"quantity of ([\d ]+) MT", table).group(1)), "0%")]
    mine = [(r["year"], r["quantity_tonnes"], squash(r["in_quota_duty"])) for r in quota if r["quota"] == f"TRQ-{n}"]
    if printed != mine:
        fail(f"TRQ-{n}: quota table differs: {printed} / {mine}")
    else:
        print(f"TRQ-{n}: {len(mine)} quota rows match")
print(f"{bad} difference(s) in {len(eu) + len(nz)} lines")
sys.exit(1 if bad else 0)
