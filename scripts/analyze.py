import csv
from pathlib import Path

WEAK = 5.0
VERY_WEAK = 4.0

rows = list(csv.DictReader(open("data/combined.csv")))
plist = list(csv.DictReader(open("projects.csv")))
projects = [r["project"] for r in plist]
repo_of_project = {r["project"]: r["repo"] for r in plist}
sc_rows = csv.DictReader(open("data/scorecard.csv"))
score_of = {r["repo"]: r["score"] for r in sc_rows}
Path("results").mkdir(exist_ok=True)

def has_bug(r):
    return r["bugs"] not in ("", "0")

def score(r):
    return float(r["score"]) if r["score"] else None

def miss_count(deps, word):
    return sum(word in r["missing"].split() for r in deps)

out = open("results/summary.csv", "w", newline="")
w = csv.writer(out)
head = ["project", "project_score", "deps", "with_bug",
        "with_score", "weak_below_5", "weak_below_4",
        "risky_bug_or_below_5", "any_missing",
        "missing_version", "missing_repo", "missing_score",
        "fully_checked_and_ok"]
w.writerow(head)
print(" | ".join(head))
for p in projects:
    deps = [r for r in rows if r["project"] == p]
    scored = [r for r in deps if score(r) is not None]
    weak5 = [r for r in scored if score(r) < WEAK]
    weak4 = [r for r in scored if score(r) < VERY_WEAK]
    bug = [r for r in deps if has_bug(r)]
    risky = [r for r in deps if has_bug(r) or r in weak5]
    miss = [r for r in deps if r["missing"]]
    ok = [r for r in scored if not r["missing"]
          and not has_bug(r) and score(r) >= WEAK]
    own = score_of.get(repo_of_project[p], "") or "missing"
    vals = [p, own, len(deps), len(bug), len(scored),
            len(weak5), len(weak4), len(risky), len(miss),
            miss_count(deps, "version"), miss_count(deps, "repo"),
            miss_count(deps, "score"), len(ok)]
    w.writerow(vals)
    print(" | ".join(str(v) for v in vals))
out.close()

by_pkg = {}
for r in rows:
    by_pkg.setdefault(r["package"], []).append(r)
shared = {}
for k, v in by_pkg.items():
    if len({r["project"] for r in v}) >= 2:
        shared[k] = v
out = open("results/shared.csv", "w", newline="")
w = csv.writer(out)
w.writerow(["package", "projects", "count", "versions", "score",
            "weak_below_5", "projects_where_it_has_bugs", "missing"])
print()
print("shared by 2 or more projects:", len(shared))
for name in sorted(shared, key=lambda k: (-len(shared[k]), k)):
    v = shared[name]
    projs = sorted({r["project"] for r in v})
    versions = sorted({r["version"] or "unknown" for r in v})
    sc = v[0]["score"]
    if not sc:
        weak = "unknown"
    elif float(sc) < WEAK:
        weak = "yes"
    else:
        weak = "no"
    buggy = sorted({r["project"] for r in v if has_bug(r)})
    miss = sorted({m for r in v for m in r["missing"].split()})
    w.writerow([name, " ".join(projs), len(projs), " ".join(versions),
                sc or "missing", weak, " ".join(buggy), " ".join(miss)])
    if weak == "yes" or buggy:
        print("  ", name, "| in", len(projs), "projects | score",
              sc or "missing", "| bugs in:", " ".join(buggy) or "none")
out.close()
