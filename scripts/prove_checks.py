#!/usr/bin/env python3
"""Prove each validator check: break one thing in a temporary copy, require exit 1."""
import copy, csv, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = {n: list(csv.DictReader(open(ROOT / f"data/{n}.csv", encoding="utf-8"))) for n in ("eu-schedule", "nz-schedule", "eu-quotas")}
E, N, Q = "eu-schedule", "nz-schedule", "eu-quotas"


def first(rs, **kw):
    return next(r for r in rs if all(r[k] == v for k, v in kw.items()))


CASES = [  # name, table, fault, expected exit
    ("unchanged", E, lambda rs: None, 0),
    ("EU line dropped", E, lambda rs: rs.pop(500), 1),
    ("EU line duplicated", E, lambda rs: rs.__setitem__(600, dict(rs[601])), 1),
    ("two EU lines swapped", E, lambda rs: rs.insert(10, rs.pop(11)), 1),
    ("code lost its first zero", E, lambda rs: rs[0].update(cn_code="1012100"), 1),
    ("empty description", E, lambda rs: rs[700].update(description=""), 1),
    ("heading trail of another line", E, lambda rs: rs[700].update(full_description=rs[900]["full_description"]), 1),
    ("base rate missing", E, lambda rs: rs[100].update(base_rate=""), 1),
    ("compound rate cut short", E, lambda rs: next(r for r in rs if " + " in r["base_rate"]).update(base_rate="10,2 +"), 1),
    ("entry-price line given a plain rate", E, lambda rs: first(rs, category="A (EP)").update(base_rate="8,8"), 1),
    ("undefined category", E, lambda rs: rs[100].update(category="B10"), 1),
    ("category moved", E, lambda rs: first(rs, category="B7").update(category="B5"), 1),
    ("B3 given the wrong date", E, lambda rs: first(rs, category="B3").update(duty_free_date="2028-01-01"), 1),
    ("beef shown as duty free", E, lambda rs: first(rs, category="TRQ-1 Beef").update(treatment="duty free from entry into force", duty_free_date="2024-05-01"), 1),
    ("quota mark lost", E, lambda rs: first(rs, category="TRQ-5 Butter").update(quota=""), 1),
    ("processed cheese quota mark lost", E, lambda rs: first(rs, cn_code="04063010").update(quota=""), 1),
    ("quota mark on the wrong line", E, lambda rs: first(rs, category="A").update(quota="TRQ-6"), 1),
    ("honey split lost", E, lambda rs: first(rs, part_of_code="Mānuka").update(part_of_code=""), 1),
    ("unknown sector", E, lambda rs: rs[50].update(sector="AGR"), 1),
    ("EU page out of range", E, lambda rs: rs[-1].update(page="2955"), 1),
    ("EU chapter relabelled", E, lambda rs: first(rs, cn_code="97060000").update(cn_code="98060000"), 1),
    ("NZ line dropped", N, lambda rs: rs.pop(40), 1),
    ("NZ line not duty free", N, lambda rs: rs[40].update(category="B3"), 1),
    ("NZ base rate garbled", N, lambda rs: rs[40].update(base_rate="Fre"), 1),
    ("NZ lines swapped", N, lambda rs: rs.insert(10, rs.pop(11)), 1),
    ("quota year dropped", Q, lambda rs: rs.pop(4), 1),
    ("quota volume wrong", Q, lambda rs: first(rs, quota="TRQ-6", year="3").update(quantity_tonnes="15476"), 1),
    ("calendar year off by one", Q, lambda rs: first(rs, quota="TRQ-5", year="3").update(calendar_year="2026"), 1),
    ("butter in-quota duty wrong", Q, lambda rs: first(rs, quota="TRQ-5", year="3").update(in_quota_duty="13,33 % of the MFN rate"), 1),
    ("unknown quota", Q, lambda rs: rs.append(dict(rs[0], quota="TRQ-10")), 1),
    ("source PDF altered", None, None, 1),
]


def run(case):
    name, table, fn, want = case
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        shutil.copytree(ROOT / "data", t / "data")
        (t / "source").mkdir()
        for f in (ROOT / "source").iterdir():
            shutil.copy(f, t / "source" / f.name) if table is None else os.symlink(f, t / "source" / f.name)
        if table is None:
            with open(next((t / "source").iterdir()), "ab") as fh:
                fh.write(b" ")
        else:
            rs = copy.deepcopy(DATA[table])
            fn(rs)
            with open(t / f"data/{table}.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(DATA[table][0]))
                w.writeheader()
                w.writerows(rs)
        p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/validate.py"), str(t)], capture_output=True, text=True)
        return name, want, p.returncode, p.stdout.strip().split("\n")[0][:110]


with ThreadPoolExecutor(4) as ex:
    results = list(ex.map(run, CASES))
ok = 0
for name, want, got, line in results:
    ok += want == got
    print(f"{'ok  ' if want == got else 'MISS'} exit {got} (want {want})  {name}: {line}")
print(f"{ok}/{len(results)} behaved as required")
sys.exit(0 if ok == len(results) else 1)
