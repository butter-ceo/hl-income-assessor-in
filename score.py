"""Scores model outputs against eval.csv.
Usage: python score.py eval.csv predictions.csv   (predictions.csv columns: id,prediction)"""
import csv, re, sys

KEYS = {"method": r"Method:\s*(\w+)", "decision": r"Decision:\s*(\w+)", "binding": r"Binding constraint:\s*(\w+)",
        "foir": r"FOIR:\s*(\d+)", "ltv": r"LTV cap:\s*(\d+)", "tenure": r"Tenure:\s*(\d+)",
        "income": r"Appraised monthly income:\s*Rs\.?\s*([\d,]+)", "eligible": r"Eligible loan:\s*Rs\.?\s*([\d,]+)"}
NUMERIC = {"income", "eligible"}  # scored within +/-2%

def parse(t):
    out = {}
    for k, pat in KEYS.items():
        m = re.search(pat, t or "", re.I)
        if m: out[k] = m.group(1).replace(",", "").upper()
    return out

gold = {r["id"]: parse(r["response"]) for r in csv.DictReader(open(sys.argv[1]))}
pred = {r["id"]: parse(r["prediction"]) for r in csv.DictReader(open(sys.argv[2]))}
hit, tot, full = {k: 0 for k in KEYS}, {k: 0 for k in KEYS}, 0
for i, g in gold.items():
    p, ok = pred.get(i, {}), True
    for k, v in g.items():
        tot[k] += 1
        good = k in p and (abs(int(p[k]) - int(v)) <= 0.02 * int(v) if k in NUMERIC and p[k].isdigit() else p[k] == v)
        hit[k] += good; ok &= good
    full += ok
for k in KEYS: print(f"{k:10s} {hit[k]}/{tot[k]}  {100*hit[k]/max(tot[k],1):.1f}%")
print(f"{'all fields':10s} {full}/{len(gold)}  {100*full/len(gold):.1f}%")
