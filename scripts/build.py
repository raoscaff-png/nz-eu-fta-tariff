#!/usr/bin/env python3
"""Build the New Zealand and EU FTA tariff dataset from the Official Journal.

Source: Free Trade Agreement between the European Union and New Zealand,
OJ L, 2024/866, 25.3.2024: Annex 2-A (rules and quotas, pages 518 to 542),
Appendix 2-A-1 (EU schedule, 1405 to 2954) and 2-A-2 (New Zealand schedule,
2956 to 4012). The schedules are printed sideways. Reads the ruled table cells
with pdfplumber and writes data/*.csv.
"""
import csv, hashlib, re, sys
from multiprocessing import Pool
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "OJ_L_202400866_EN.pdf"
OUT = ROOT / "data"
EU_PAGES, NZ_PAGES, QUOTA_PAGES, WORKERS = range(1405, 2955), range(2956, 4013), range(525, 538), 6

# Annex 2-A, Section A. Year 0 runs from entry into force (1 May 2024) to
# 31 December 2024, so Year N starts on 1 January of 2024 + N.
RULES = {
    "A": ("duty free from entry into force", "2024-05-01", "3(a)"),
    "B3": ("four equal annual cuts to zero", "2027-01-01", "3(b)"),
    "B5": ("six equal annual cuts to zero", "2029-01-01", "3(c)"),
    "B7": ("eight equal annual cuts to zero", "2031-01-01", "3(d)"),
    "A (EP)": ("percentage duty removed from entry into force; entry-price duty kept", "", "3(e)"),
    "B3 (EP)": ("percentage duty removed in four equal annual cuts by 1 January 2027; entry-price duty kept", "", "3(f)"),
}
QUOTA_PARA = {1: "21", 2: "22", 3: "23", 4: "24", 5: "25", 6: "26", 7: "27", 8: "28", 9: "29"}
IN_QUOTA = "base rate, except within the yearly quota"
# The Official Journal prints this one line without its code. 1106.30.10 is the
# only code in the Combined Nomenclature between its neighbours.
UNPRINTED = {(1621, "-- Of bananas"): "1106.30.10"}


def text(chars):
    """Sideways text: each line runs up the page, and lines go left to right.

    Superscripts and subscripts sit off the line, so they join the nearest one.
    """
    chars = list(chars)
    if not chars:
        return ""
    size = lambda c: c["x1"] - c["x0"]  # the page is turned, so type size runs across it
    full = max(map(size, chars))
    lines = []
    for c in sorted((c for c in chars if size(c) > 0.85 * full), key=lambda c: c["matrix"][4]):
        if lines and c["matrix"][4] - lines[-1][0] < 4:
            lines[-1][1].append(c)
        else:
            lines.append((c["matrix"][4], [c]))
    for c in chars:
        if size(c) <= 0.85 * full:
            mid = lambda v: (v["x0"] + v["x1"]) / 2
            min(lines, key=lambda g: abs(mid(g[1][0]) - mid(c)))[1].append(c)
    out = []
    for _, line in lines:
        s, prev = "", None
        for c in sorted(line, key=lambda c: -c["bottom"]):
            if c["text"].isspace():
                s, prev = s + " ", None
                continue
            if prev is not None and prev - c["bottom"] > 0.18 * full:
                s += " "
            s, prev = s + c["text"], c["top"]
        out.append(s)
    joined = "\n".join(x.strip() for x in out)
    joined = re.sub(r"(?<=\w-)\n(?=\w)(?!and\b|or\b)", "", joined)  # a hyphenated word split at a line end
    return re.sub(r"\s+", " ", joined).strip()


def cells(pages):
    out = []
    with pdfplumber.open(PDF) as pdf:
        for n in pages:
            page = pdf.pages[n - 1]
            side = [c for c in page.chars if abs(c["matrix"][0]) < 0.01]
            for table in page.find_tables():
                for column in zip(*[r.cells for r in table.rows[::-1]]):
                    out.append((n, [text(c for c in side if b and b[0] <= (c["x0"] + c["x1"]) / 2 < b[2]
                                         and b[1] <= (c["top"] + c["bottom"]) / 2 < b[3]) for b in column]))
            page.flush_cache()
    return out


def paths(rows, width):
    """Yield (page, cells, full description) for each tariff line, naming the headings above it."""
    above = {}
    for page, r in rows:
        if len(r) != width:
            raise SystemExit(f"page {page}: {len(r)} columns")
        if r[0].startswith("Tariff ") and "Category" in r and "Description" in r:
            continue  # the heading row, repeated on every page
        desc = r[2] if width == 7 else r[1]
        code = UNPRINTED.get((page, desc)) or r[0]
        rated = r[5] if width == 7 else r[3]
        if re.fullmatch(r"\d\d", code) or (not code and re.match(r"[IVX]+\. ", desc)):
            continue  # chapter and sub-chapter titles
        m = re.match(r"(-+) ?(.*)", desc)
        level, words = (len(m.group(1)), m.group(2)) if m else (0, desc)
        above = {k: v for k, v in above.items() if k < level} | {level: words.rstrip(":")}
        if rated:
            yield page, code, r, " > ".join(above[k] for k in sorted(above))
        elif any(r[3:]) if width == 7 else r[2]:
            raise SystemExit(f"unparsed row on page {page}: {r}")


def eu(rows):
    out = []
    for page, code, r, full in paths(rows, 7):
        part = "other than Mānuka" if r[2].startswith("Natural honey") and code.startswith("ex") else "Mānuka" if code.startswith("ex") else ""
        quota = ", ".join(f"TRQ-{n}" for n in re.findall(r"TRQ-(\d)", r[5]))
        digits = re.sub(r"\D", "", code)
        if quota:
            treatment, date = IN_QUOTA, ""
            note = ", ".join(QUOTA_PARA[int(q[-1])] for q in quota.split(", "))
            if "B7" in r[5]:
                treatment, date = "beef fat: " + IN_QUOTA + "; other fat: eight equal annual cuts to zero by 1 January 2031", ""
                note += ", 3(d)"
        else:
            treatment, date, note = RULES[r[5]]
            if digits.startswith(("040630", "040640")):  # Annex 2-A, paragraph 26(b) and (c)
                quota, treatment, note = "TRQ-6", "duty free within the yearly quota; eight equal annual cuts to zero outside it", "3(d), 26"
        out.append({"cn_code": digits, "part_of_code": part, "sector": r[1], "description": r[2], "full_description": full,
                    "base_rate": r[3], "category": r[5], "treatment": treatment, "duty_free_date": date, "quota": quota,
                    "rate_footnote": r[4], "note": r[6] if r[0] else "Code not printed in the Official Journal; supplied from the Combined Nomenclature",
                    "annex_2a_paragraph": note, "page": page})
    return out


def nz(rows):
    return [{"tariff_code": code.replace(".", ""), "description": r[1], "full_description": full, "base_rate": r[2],
             "category": r[3], "treatment": RULES[r[3]][0], "duty_free_date": RULES[r[3]][1], "page": page}
            for page, code, r, full in paths(rows, 4)]


def quotas():
    out, now = {}, None
    with pdfplumber.open(PDF) as pdf:
        for n in QUOTA_PAGES:
            body = pdf.pages[n - 1].extract_text()
            for m in re.finditer(r"^\d\d\. TRQ-(\d) (.+?) tariff rate quota|^Year (\d)(?: \(Entry into force\))? ([\d ]+) MT (.+)$"
                                 r"|free in the aggregate annual quantity of ([\d ]+) MT", body.replace("duty-\nfree", "duty-free"), re.M):
                if m[1]:
                    now = (f"TRQ-{m[1]}", m[2])
                elif now and m[3] is not None:
                    out.setdefault((now, int(m[3])), (m[4], m[5], n))  # later tables on a page are WTO quotas
                elif now and now[0] in ("TRQ-8", "TRQ-9"):
                    out.setdefault((now, 0), (m[6], "0%", n))
    last = {q: max(y for (k, y) in out if k == q) for q, _ in out}
    return [{"quota": q[0], "product": q[1], "year": y, "calendar_year": 2024 + y, "and_every_year_after": "yes" if last[q] == y else "no",
             "quantity_tonnes": v[0].replace(" ", ""), "weight_basis": "carcass weight equivalent" if q[0] in ("TRQ-1", "TRQ-2", "TRQ-3") else "not stated",
             "in_quota_duty": v[1].strip(), "page": v[2]} for (q, y), v in out.items()]


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    OUT.mkdir(exist_ok=True)
    with Pool(WORKERS) as pool:
        jobs = [p[i::WORKERS] for p in (EU_PAGES, NZ_PAGES) for i in range(WORKERS)]
        rows = sorted((x for part in pool.map(cells, jobs, chunksize=1) for x in part), key=lambda x: x[0])
    e, z, q = eu(x for x in rows if x[0] in EU_PAGES), nz(x for x in rows if x[0] in NZ_PAGES), quotas()
    write("eu-schedule.csv", e)
    write("nz-schedule.csv", z)
    write("eu-quotas.csv", q)
    (OUT / "source-files.sha256").write_text(f"{hashlib.sha256(PDF.read_bytes()).hexdigest()}  source/{PDF.name}\n")
    print(f"EU rows {len(e)}, NZ rows {len(z)}, quota rows {len(q)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
