"""Release-facts quiz through the running vLLM server: 49 held-out questions, scored on exact facts.
  python3 facts_eval.py <eval.jsonl> <out.json>
"""
import json, re, sys, time, urllib.request

API = "http://localhost:8000/v1"
MODEL = json.load(urllib.request.urlopen(API + "/models"))["data"][0]["id"]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def facts(t):
    f = {re.sub(r"(st|nd|rd|th)(?=,? \d{4})", "", x).replace(",", "")
         for x in re.findall(rf"(?:{MONTHS}) \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}", t)}
    f |= set(re.findall(r"`([^`]+)`", t)) | set(re.findall(rf"(?:{MONTHS}) \d{{4}}", t))
    return f


def norm(t):
    return re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", t).replace(",", "")


rows = [json.loads(l) for l in open(sys.argv[1])]
hits = tot = allok = n_f = 0; out = []; t0 = time.time()
for r in rows:
    body = json.dumps({"model": MODEL, "messages": r["messages"][:-1], "max_tokens": 300, "temperature": 0,
                       "reasoning_effort": "none"}).encode()
    gen = json.load(urllib.request.urlopen(urllib.request.Request(API + "/chat/completions", body,
                                                                  {"Content-Type": "application/json"}), timeout=300))
    gen = gen["choices"][0]["message"]["content"] or ""
    ref = r["messages"][-1]["content"]; fs = facts(ref); g = norm(gen)
    h = sum(norm(x) in g for x in fs); hits += h; tot += len(fs)
    if fs:
        n_f += 1; allok += h == len(fs)
    out.append({"q": r["messages"][1]["content"], "ref": ref, "gen": gen, "facts": len(fs), "hit": h})
res = {"model": MODEL, "questions": len(rows), "fact_recall": hits / max(tot, 1),
       "all_facts_correct": allok / max(n_f, 1), "seconds": round(time.time() - t0)}
json.dump({"summary": res, "samples": out}, open(sys.argv[2], "w"), indent=1)
print(json.dumps(res))
