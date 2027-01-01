#!/usr/bin/env python3
"""Validate data/*.csv. Exits 1 on any failure. Standard library only.

The contract is pinned here, not read from the data: line counts, the staging
categories and dates Annex 2-A defines, and the quotas it sets.
"""
import csv, hashlib, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
TRQ = {"TRQ-1 Beef": ("TRQ-1", 23), "TRQ-1 Beef (beef) / B7 (non-beef)": ("TRQ-1", 2), "TRQ-2 Fresh/Chilled Sheep and Goat Meat": ("TRQ-2", 13),
       "TRQ-3 Frozen Sheep and Goat Meat": ("TRQ-3", 14), "TRQ-2 Fresh/Chilled Sheep and Goat Meat & TRQ-3 Frozen Sheep and Goat Meat": ("TRQ-2, TRQ-3", 2),
       "TRQ-4 Milk Powders": ("TRQ-4", 13), "TRQ-5 Butter": ("TRQ-5", 10), "TRQ-6 Cheese": ("TRQ-6", 36),
       "TRQ-7 Dairy PAPs and High Protein Whey": ("TRQ-7", 15), "TRQ-8 Sweetcorn": ("TRQ-8", 2), "TRQ-9 Ethanol": ("TRQ-9", 3)}
COUNT = {"A": 8953, "B3": 203, "B5": 84, "B7": 132, "A (EP)": 24, "B3 (EP)": 5} | {k: n for k, (_, n) in TRQ.items()}
DATE = {"A": "2024-05-01", "B3": "2027-01-01", "B5": "2029-01-01", "B7": "2031-01-01"}
WORDS = {"A": "duty free from entry into force", "B3": "four equal annual cuts to zero", "B5": "six equal annual cuts to zero", "B7": "eight equal annual cuts to zero",
         "A (EP)": "entry-price duty kept", "B3 (EP)": "1 January 2027; entry-price duty kept"}
TONNES = {"TRQ-1": [3333, 4286, 5238, 6190, 7143, 8095, 9048, 10000], "TRQ-2": [4433, 5911, 7389, 8867, 10344, 11822, 13300],
          "TRQ-3": [8233, 10978, 13722, 16467, 19211, 21956, 24700], "TRQ-4": [5000, 6428, 7857, 9286, 10714, 12143, 13571, 15000],
          "TRQ-5": [5000, 6428, 7857, 9286, 10714, 12143, 13571, 15000], "TRQ-6": [8333, 10714, 13095, 15467, 17857, 20238, 22619, 25000],
          "TRQ-7": [1167, 1556, 1945, 2334, 2722, 3111, 3500], "TRQ-8": [800], "TRQ-9": [4000]}
DUTY = {"TRQ-1": ["7,5 %"] * 8, "TRQ-4": ["20 % of the MFN rate"] * 8,
        "TRQ-5": [f"{x} % of the MFN rate" for x in ("20", "15", "13,33", "11,64", "9,98", "8,32", "6,66", "5")]}
RATE = re.compile(r"(EP|\d+([.,]\d+)?( |$))")
CHAPTERS = {f"{i:02d}" for i in range(1, 98) if i != 77}
fails = []
eu, nz, quota = (list(csv.DictReader(open(ROOT / f"data/{n}.csv", encoding="utf-8"))) for n in ("eu-schedule", "nz-schedule", "eu-quotas"))

if Counter(r["category"] for r in eu) != COUNT:
    fails.append("EU category counts differ from the contract")
prev = ("", 0)
for r in eu:
    c, s, q = r["cn_code"], r["category"], r["quota"]
    if not re.fullmatch(r"\d{8}", c):
        fails.append(f"EU {c!r}: code is not 8 digits")
    if c < prev[0] or (c == prev[0] and not r["part_of_code"]):
        fails.append(f"EU {c}: duplicate or out of order after {prev[0]}")
    if not r["description"] or not r["full_description"].endswith(re.sub(r"^-+ ?", "", r["description"]).rstrip(":")):
        fails.append(f"EU {c}: description empty or not at the end of the full description")
    if not RATE.match(r["base_rate"]) or r["base_rate"].removesuffix("% sacchar,").endswith((",", "+", "MAX", "MIN")) or ("EP" in s) != (r["base_rate"] == "EP"):
        fails.append(f"EU {c}: base rate {r['base_rate']!r} is malformed or does not fit category {s}")
    if s in TRQ:
        if q != TRQ[s][0] or r["duty_free_date"] or "within the yearly quota" not in r["treatment"]:
            fails.append(f"EU {c}: quota, date or treatment does not match category {s}")
    elif s not in WORDS:
        fails.append(f"EU {c}: category {s!r} is not defined in Annex 2-A")
    elif r["duty_free_date"] != DATE.get(s, "") or WORDS[s] not in r["treatment"]:
        fails.append(f"EU {c}: treatment or date does not match category {s}")
    elif q != ("TRQ-6" if c.startswith(("040630", "040640")) else ""):
        fails.append(f"EU {c}: quota {q!r} does not belong with category {s}")
    if r["sector"] not in ("AGRI", "FISH", "INDUSTRY", "PAPS") and not r["note"].startswith("Code not printed"):
        fails.append(f"EU {c}: sector {r['sector']!r}")
    if not 1405 <= int(r["page"]) <= 2954 or int(r["page"]) < prev[1]:
        fails.append(f"EU {c}: page {r['page']} out of range or order")
    prev = (c, int(r["page"]))
if [r["cn_code"] for r in eu if r["part_of_code"]] != ["04090000"] * 2 or sum(r["note"].startswith("Code not printed") for r in eu) != 1:
    fails.append("EU: the honey split or the unprinted code is not as expected")

prev = ("", 0)
for r in nz:
    c = r["tariff_code"]
    if not re.fullmatch(r"\d{8}", c):
        fails.append(f"NZ {c!r}: code is not 8 digits")
    if c <= prev[0] and (prev[0], c) != ("21069098", "21069097"):  # printed in that order
        fails.append(f"NZ {c}: duplicate or out of order after {prev[0]}")
    if (r["category"], r["duty_free_date"], r["treatment"]) != ("A", DATE["A"], WORDS["A"]):
        fails.append(f"NZ {c}: every line is category A, duty free from entry into force")
    if not r["description"] or not r["full_description"].endswith(re.sub(r"^-+ ?", "", r["description"]).rstrip(":")):
        fails.append(f"NZ {c}: description empty or not at the end of the full description")
    if not re.fullmatch(r"Free|Parts|\d+(\.\d+)? ?%|\$\d+\.\d+/(l al|kg) ?\*", r["base_rate"]) and not (c in ("33062010", "40027001") and not r["base_rate"]):
        fails.append(f"NZ {c}: base rate {r['base_rate']!r}")
    if not 2956 <= int(r["page"]) <= 4012 or int(r["page"]) < prev[1]:
        fails.append(f"NZ {c}: page {r['page']} out of range or order")
    prev = (c, int(r["page"]))
if len(nz) != 7926:
    fails.append(f"NZ: {len(nz)} lines, expected 7926")
for label, rows, key in (("EU", eu, "cn_code"), ("NZ", nz, "tariff_code")):
    heads = {}
    for r in rows:  # every line of a 4-digit heading starts its trail with the same words
        if r.get("part_of_code"):
            continue
        top = r["full_description"].split(" > ")[0]
        if heads.setdefault(r[key][:4], top) != top:
            fails.append(f"{label} {r[key]}: the full description starts under another heading")
    odd = CHAPTERS ^ {r[key][:2] for r in rows}
    if odd:
        fails.append(f"{label}: chapters missing or not in the tariff: {sorted(odd)}")

for q, t in TONNES.items():
    want = [(str(i), str(2024 + i), "yes" if i == len(t) - 1 else "no", str(x), DUTY.get(q, ["0%"] * len(t))[i].replace(" ", "")) for i, x in enumerate(t)]
    if [(r["year"], r["calendar_year"], r["and_every_year_after"], r["quantity_tonnes"], r["in_quota_duty"].replace(" ", "")) for r in quota if r["quota"] == q] != want:
        fails.append(f"{q}: yearly quantities or duties differ from the contract")
if {r["quota"] for r in quota} != set(TONNES):
    fails.append("unknown or missing quota")
for line in open(ROOT / "data/source-files.sha256"):
    digest, name = line.split()
    p = ROOT / name
    if not p.exists():
        fails.append(f"source file {name} missing: run scripts/download.sh")
    elif hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        fails.append(f"source file {name} changed since build")
for f in fails[:40]:
    print("FAIL", f)
print(f"{len(fails)} failure(s); EU rows {len(eu)}, NZ rows {len(nz)}, quota rows {len(quota)}")
sys.exit(1 if fails else 0)
