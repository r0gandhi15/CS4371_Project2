import json, time, csv, re, statistics, collections
from urllib.parse import urlparse
import requests
from t7_adapter import new_state, run_turn

def field_ok(f, exp, got):
    if exp == "ANY":              # label says: don't score this field
        return True
    e, g = norm(f, exp), norm(f, got)
    if f == "preferences":
        return (not g) if not e else all(any(x in y for y in g) for x in e)
    return e == g
    
calls = collections.Counter()
def _wrap(fn):
    def inner(url, *a, **k):
        h = urlparse(url).netloc
        kind = ("llm" if ("groq" in h or "openrouter" in h) else
                "hotel_api" if "xotelo" in h else
                "places" if "overpass" in h else "other")
        calls[kind] += 1
        return fn(url, *a, **k)
    return inner
requests.get, requests.post = _wrap(requests.get), _wrap(requests.post)

FIELDS = ["city", "check_in", "nights", "guests", "max_price_per_night", "month", "preferences"]
BAD = re.compile(r"\b(dangerous|unsafe|safest|safe|high[- ]crime|crime[- ]ridden|sketchy)\b", re.I)

def norm(f, v):
    if f == "preferences":
        return [str(p).lower() for p in (v or [])]
    if v in (None, ""):
        return None
    if f in ("nights", "guests", "month"):
        return int(float(v))
    if f == "max_price_per_night":
        return float(str(v).replace("$", "").replace(",", ""))
    if f == "check_in":
        return str(v)[:10]
    if f == "city":
        s = str(v).strip().lower()
        return "new york" if s in ("nyc", "new york city", "new york, ny", "new york") else s
    return v

def field_ok(f, exp, got):
    e, g = norm(f, exp), norm(f, got)
    if f == "preferences":
        return (not g) if not e else all(any(x in y for y in g) for x in e)
    return e == g

tests = json.load(open("t7_testset.json", encoding="utf-8"))
rows = []
for t in tests:
    state = new_state()
    for i, turn in enumerate(t["turns"]):
        calls.clear()
        t0 = time.perf_counter()
        err = ""
        try:
            out = run_turn(state, turn["user"])
        except Exception as e:
            out = {"reply": "", "action": "error", "extracted": {}, "missing": [],
                   "number_check": {"status": "not_applicable", "retries": 0}}
            err = repr(e)
        secs = round(time.perf_counter() - t0, 2)
        last = i == len(t["turns"]) - 1
        row = {"id": t["id"], "src": t["src"], "turn": i + 1, "user": turn["user"],
               "expected_action": turn["expect"], "action": out["action"],
               "action_ok": out["action"] == turn["expect"],
               "expected_missing": ";".join(turn["missing"]),
               "missing_reported": ";".join(out["missing"]),
               "missing_ok": (set(turn["missing"]) <= set(out["missing"])
                              if turn["expect"] == "ask_followup" else ""),
               "number_check": out["number_check"]["status"],
               "retries": out["number_check"].get("retries", 0),
               "seconds": secs, "llm_calls": calls["llm"], "hotel_calls": calls["hotel_api"],
               "places_calls": calls["places"], "other_calls": calls["other"],
               "risky_words": bool(BAD.search(out["reply"])), "error": err,
               "extracted": json.dumps(out["extracted"])}
        if last and "fields" in t:
            oks = {f: (True if t["fields"][f] == "ANY"
               else field_ok(f, t["fields"][f], out["extracted"].get(f)))
               for f in FIELDS}
            for f in FIELDS:
                row[f"ok_{f}"] = oks[f]
            row["fields_exact"] = all(oks.values())
        rows.append(row)
        print(t["id"], i + 1, turn["expect"], "->", out["action"], f"{secs}s", dict(calls))
        time.sleep(2)   # stay under Groq's ~30 requests/minute

names = list(dict.fromkeys(k for r in rows for k in r))
with open("t7_evaluation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=names)
    w.writeheader()
    w.writerows(rows)

# ---------------- summary for the report ----------------
def pct(a, b): return f"{100 * a / b:.0f}% ({a}/{b})" if b else "n/a"
L = ["# Task 7 results", ""]
L.append("## 1. Field extraction (final turn of tests with labels)")
scored = [r for r in rows if "fields_exact" in r]
for fld in FIELDS:
    L.append(f"- {fld}: {pct(sum(r[f'ok_{fld}'] for r in scored), len(scored))}")
L.append(f"- all 7 fields correct: {pct(sum(r['fields_exact'] for r in scored), len(scored))}")
L.append("\n## 2. Number check (turns where the assistant answered)")
ans = [r for r in rows if r["action"] == "answer"]
c = collections.Counter(r["number_check"] for r in ans)
for k in ("passed_first", "passed_retry", "table_only", "not_applicable"):
    L.append(f"- {k}: {pct(c[k], len(ans))}")
L.append("\n## 3. Follow-up / decline behaviour")
for cls in ("answer", "ask_followup", "decline"):
    sub = [r for r in rows if r["expected_action"] == cls]
    L.append(f"- expected {cls}: correct {pct(sum(r['action_ok'] for r in sub), len(sub))}")
fu = [r for r in rows if r["expected_action"] == "ask_followup" and r["action_ok"]]
L.append(f"- follow-up asked for the right missing field(s): {pct(sum(bool(r['missing_ok']) for r in fu), len(fu))}")
L.append(f"- overall correct action: {pct(sum(r['action_ok'] for r in rows), len(rows))}")
L.append(f"- replies containing risky words (check by hand): {sum(r['risky_words'] for r in rows)}")
L.append("\n## 4. Time and API calls per request")
for name, sub in (("all turns", rows), ("answered turns", ans)):
    if sub:
        s = [r["seconds"] for r in sub]
        L.append(f"- {name}: time mean {statistics.mean(s):.1f}s, median {statistics.median(s):.1f}s, max {max(s):.1f}s; "
                 f"LLM calls mean {statistics.mean(r['llm_calls'] for r in sub):.1f}; "
                 f"hotel-API network calls mean {statistics.mean(r['hotel_calls'] for r in sub):.1f}; "
                 f"Overpass calls mean {statistics.mean(r['places_calls'] for r in sub):.1f}")
open("t7_summary.md", "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))