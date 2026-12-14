import csv
import json
from pathlib import Path

LOW = 5
raw = json.load(open("data/scorecard_raw.json"))
total_repos = len(raw)
Path("results").mkdir(exist_ok=True)

stats = {}
for repo, data in raw.items():
    for c in data.get("checks", []):
        s = stats.setdefault(c["name"], {"result": 0, "low": 0, "zero": 0, "none": 0, "total": 0})
        sc = c.get("score")
        if sc is None or sc < 0:
            s["none"] += 1
            continue
        s["result"] += 1
        s["total"] += sc
        if sc < LOW:
            s["low"] += 1
        if sc == 0:
            s["zero"] += 1

def enough(s):
    return s["result"] + s["none"] >= total_repos / 2

def share(s):
    return s["low"] / s["result"] if s["result"] else 0

out = open("results/checks.csv", "w", newline="")
w = csv.writer(out)
w.writerow(["check", "repos_with_result", "below_5", "share_below_5", "score_0",
            "no_result", "not_in_data", "average", "enough_data"])
print("repos:", total_repos)
print("check | with result | below 5 | share | score 0 | no result | not in data | average | enough data")
for name in sorted(stats, key=lambda n: (not enough(stats[n]), -share(stats[n]), n)):
    s = stats[name]
    avg = round(s["total"] / s["result"], 1) if s["result"] else ""
    pct = str(round(100 * share(s))) + "%"
    missing = total_repos - s["result"] - s["none"]
    row = [name, s["result"], s["low"], pct, s["zero"], s["none"], missing, avg,
           "yes" if enough(s) else "no"]
    w.writerow(row)
    print(" | ".join(str(v) for v in row))
out.close()
