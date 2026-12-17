"""Generates synthetic train/eval data for the Home-Loan Income Assessor (Open Rulebook v1).
All borrowers are invented. Usage: python generate.py"""
import csv, random, math

MARGIN = {"trader": 8, "manufacturer": 10, "services business": 15}
PROFESSIONALS = ["doctor", "chartered accountant", "architect"]

def inr(n):
    s = str(int(n))
    if len(s) <= 3: return "Rs " + s
    last3, rest, parts = s[-3:], s[:-3], []
    while len(rest) > 2:
        parts.insert(0, rest[-2:]); rest = rest[:-2]
    if rest: parts.insert(0, rest)
    return "Rs " + ",".join(parts) + "," + last3

def rnd(lo, hi, step): return random.randrange(lo, hi + 1, step)

def make_case():
    c = {}
    r = random.random()
    c["age"] = random.randint(25, 62)
    if r < 0.25:
        c["emp"], c["kind"] = "Salaried", "salaried employee"
        c["salary"] = rnd(30000, 300000, 1000)
        c["variable"] = random.choice([0, 0, rnd(5000, 40000, 1000)])
    elif r < 0.40:
        c["emp"], c["kind"] = "Self-employed", random.choice(PROFESSIONALS)
        c["itr_years"] = random.choice([0, 1, 2, 2])
        c["receipts"] = rnd(1200000, 15000000, 50000)
    else:
        c["emp"], c["kind"] = "Self-employed", random.choice(list(MARGIN))
        c["itr_years"] = random.choices([2, 1, 0], [55, 25, 20])[0]
    if c["emp"] == "Self-employed":
        if c["itr_years"] == 2:
            c["pat1"] = rnd(300000, 4000000, 10000)
            c["pat2"] = max(100000, int(c["pat1"] * random.uniform(0.6, 1.6)) // 10000 * 10000)
            c["dep1"] = rnd(0, 500000, 10000); c["dep2"] = rnd(0, 500000, 10000)
        c["gst"] = rnd(3000000, 50000000, 100000) if random.random() < 0.7 else None
    c["rent"] = rnd(8000, 60000, 1000) if random.random() < 0.3 else 0
    c["rent_doc"] = random.random() < 0.7
    c["emis"] = 0 if random.random() < 0.5 else rnd(5000, 80000, 1000)
    c["prop"] = rnd(2000000, 30000000, 100000)
    c["req"] = max(500000, int(c["prop"] * random.uniform(0.5, 0.95)) // 100000 * 100000)
    c["rate"] = random.choice([8.25, 8.5, 8.75, 9.0, 9.25, 9.5, 9.75, 10.0, 10.5])
    c["tenure"] = random.choice([10, 15, 20, 25, 30])
    return c

def prompt(c):
    L = ["Assess home-loan eligibility under Open Rulebook v1.",
         f"Applicant: {c['emp']}, {c['kind']}, age {c['age']}"]
    if c["emp"] == "Salaried":
        L.append(f"Net monthly salary: {inr(c['salary'])}. Average monthly variable pay: {inr(c['variable'])}")
    else:
        if c["itr_years"] == 2:
            L.append(f"ITR: 2 years filed. PAT previous year {inr(c['pat1'])}, latest year {inr(c['pat2'])}. "
                     f"Depreciation previous year {inr(c['dep1'])}, latest year {inr(c['dep2'])}")
        else:
            L.append(f"ITR: {c['itr_years']} year(s) filed")
        if "receipts" in c: L.append(f"Gross professional receipts (latest year): {inr(c['receipts'])}")
        L.append("GST turnover (last 12 months): " + (inr(c["gst"]) if c["gst"] else "not available"))
    L.append("Rental income: " + (f"{inr(c['rent'])} per month, {'documented' if c['rent_doc'] else 'not documented'}" if c["rent"] else "none"))
    L.append(f"Existing EMIs: {inr(c['emis'])} per month")
    L.append(f"Property value: {inr(c['prop'])}")
    L.append(f"Loan requested: {inr(c['req'])} for {c['tenure']} years at {c['rate']}% p.a.")
    return "\n".join(L)

def assess(c):
    """Returns (response_text, fields dict). This function IS Open Rulebook v1."""
    f, w = {}, []
    # 1. method + base income
    if c["emp"] == "Salaried":
        f["method"] = "SALARIED"
        base = c["salary"] + c["variable"] // 2
        w.append(f"net salary {inr(c['salary'])} + 50% of variable pay {inr(c['variable'])} = {inr(base)} a month.")
    elif c["kind"] in PROFESSIONALS and c["itr_years"] >= 1:
        f["method"] = "GROSS_RECEIPTS"
        base = c["receipts"] // 2 // 12
        w.append(f"professional with ITR filed, so 50% of gross receipts {inr(c['receipts'])} = {inr(c['receipts']//2)} a year = {inr(base)} a month.")
    elif c["itr_years"] == 2:
        f["method"] = "NET_PROFIT"
        a, b = c["pat1"] + c["dep1"], c["pat2"] + c["dep2"]
        if b < a:
            yr = b; w.append(f"cash profit (PAT + depreciation) fell from {inr(a)} to {inr(b)}, so only the latest year is used: {inr(yr)} a year")
        else:
            yr = (a + b) // 2; w.append(f"cash profit (PAT + depreciation) was {inr(a)} then {inr(b)}, not falling, so the average is used: {inr(yr)} a year")
        base = yr // 12; w[-1] += f" = {inr(base)} a month."
    elif c["gst"]:
        f["method"] = "GST_SURROGATE"
        m = MARGIN[c["kind"]] if c["kind"] in MARGIN else 15
        yr = c["gst"] * m // 100; base = yr // 12
        w.append(f"fewer than 2 ITRs, GST returns available, so {m}% margin on turnover {inr(c['gst'])} = {inr(yr)} a year = {inr(base)} a month.")
    else:
        f["method"] = f["decision"] = "NOT_ASSESSABLE"
        txt = ("Method: NOT_ASSESSABLE\nWorking: fewer than 2 years of ITR and no GST returns, so no income method applies.\n"
               "Decision: NOT_ASSESSABLE\nNext step: ask for 2 years of ITR with computation, or 12 months of GST returns.")
        return txt, f
    if c["rent"]:
        if c["rent_doc"]:
            add = c["rent"] * 70 // 100; base += add
            w.append(f"Add 70% of documented rent {inr(c['rent'])} = {inr(add)}.")
        else:
            w.append("Rent is not documented, so it is ignored.")
    inc = base // 100 * 100
    f["income"] = inc
    foir = 50 if inc < 50000 else 55 if inc <= 100000 else 60
    f["foir"] = foir
    cap = inc * foir // 100 - c["emis"]
    f["emi_capacity"] = cap
    retire = 60 if c["emp"] == "Salaried" else 70
    ten = min(c["tenure"], 30, retire - c["age"])
    out = [f"Method: {f['method']}", "Working: " + " ".join(w), f"Appraised monthly income: {inr(inc)}",
           f"FOIR: {foir}%", f"EMI capacity: {inr(inc*foir//100)} - existing EMIs {inr(c['emis'])} = {inr(max(cap,0)) if cap>=0 else '-'+inr(-cap)}"]
    if cap <= 0:
        f["decision"] = "NOT_ELIGIBLE"
        return "\n".join(out + ["Decision: NOT_ELIGIBLE", "Reason: existing EMIs use up the full FOIR limit."]), f
    if ten < 5:
        f["decision"] = "NOT_ELIGIBLE"
        return "\n".join(out + [f"Tenure: {max(ten,0)} years available to age {retire}", "Decision: NOT_ELIGIBLE",
                                "Reason: less than 5 years of tenure left before the age limit."]), f
    f["tenure"] = ten
    r, n = c["rate"] / 1200, ten * 12
    inc_loan = int(cap * (1 - (1 + r) ** -n) / r) // 10000 * 10000
    ltv = 90 if c["prop"] <= 3000000 else 80 if c["prop"] <= 7500000 else 75
    ltv_loan = c["prop"] * ltv // 100
    f["ltv"] = ltv; f["income_loan"] = inc_loan
    opts = [("REQUESTED", c["req"]), ("LTV", ltv_loan), ("INCOME", inc_loan)]
    bind, elig = min(opts, key=lambda x: x[1])
    elig = elig // 10000 * 10000
    f["eligible"] = elig; f["binding"] = bind; f["decision"] = "ELIGIBLE"
    out += [f"Tenure: {ten} years" + (f" (limited by age {retire})" if ten < c["tenure"] else ""),
            f"Income-based eligibility: {inr(inc_loan)}", f"LTV cap: {ltv}% = {inr(ltv_loan)}",
            f"Eligible loan: {inr(elig)}", f"Binding constraint: {bind}", "Decision: ELIGIBLE"]
    return "\n".join(out), f

def build(n, seed, exclude=()):
    random.seed(seed); rows, seen = [], set(exclude)
    while len(rows) < n:
        c = make_case(); p = prompt(c)
        if p in seen: continue
        seen.add(p); rows.append((p, assess(c)[0]))
    return rows

if __name__ == "__main__":
    train = build(500, 17)
    ev = build(60, 99, exclude=[p for p, _ in train])
    for name, rows in (("train.csv", train), ("eval.csv", ev)):
        with open(name, "w", newline="") as fh:
            wr = csv.writer(fh); wr.writerow(["id", "prompt", "response"])
            for i, (p, a) in enumerate(rows): wr.writerow([i, p, a])
    print(train[0][0], "\n---\n", train[0][1])
