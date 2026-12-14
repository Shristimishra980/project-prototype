import csv
import json
import re
from pathlib import Path

def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower().strip()

projects = [r["project"] for r in csv.DictReader(open("projects.csv"))]
repo_of = {r["package"]: r for r in csv.DictReader(open("data/repos.csv"))}
score_of = {r["repo"]: r for r in csv.DictReader(open("data/scorecard.csv"))}

no_version = {}
for r in csv.DictReader(open("runtime/no_exact_version.csv")):
    no_version.setdefault(r["project"], set()).add(r["package"])

out = open("data/combined.csv", "w", newline="")
w = csv.writer(out)
w.writerow(["project", "package", "version", "bugs", "bug_ids", "repo", "score", "missing", "missing_reason", "note"])

for p in projects:
    bugs = {}
    d = json.load(open("osv/" + p + ".json"))
    for res in d.get("results", []):
        for item in res.get("packages", []):
            groups = item.get("groups", [])
            ids = [g["ids"][0] for g in groups] if groups else [v["id"] for v in item.get("vulnerabilities", [])]
            bugs[(norm(item["package"]["name"]), item["package"]["version"])] = ids
    rows = []
    for line in Path("runtime/" + p + "-requirements.txt").read_text().split():
        name, ver = line.split("==")
        rows.append((name, ver))
    for name in sorted(no_version.get(p, [])):
        rows.append((name, ""))
    counts = {"rows": 0, "with_bugs": 0, "no_version": 0, "no_repo": 0, "no_score": 0}
    for name, ver in rows:
        missing = []
        reasons = []
        if ver:
            ids = bugs.get((name, ver), [])
            bug_count = str(len(ids))
            if ids:
                counts["with_bugs"] += 1
        else:
            ids = []
            bug_count = ""
            missing.append("version")
            reasons.append("no exact version in lockfile")
            counts["no_version"] += 1
        rinfo = repo_of.get(name, {})
        repo = rinfo.get("repo", "")
        score = ""
        note = ""
        if not repo:
            missing.append("repo")
            reasons.append(rinfo.get("missing_reason") or "package not looked up")
            counts["no_repo"] += 1
        else:
            sinfo = score_of.get(repo, {})
            score = sinfo.get("score", "")
            note = sinfo.get("note", "")
            if not score:
                missing.append("score")
                reasons.append(sinfo.get("missing_reason") or "repo not looked up")
                counts["no_score"] += 1
        counts["rows"] += 1
        w.writerow([p, name, ver, bug_count, " ".join(ids), repo, score, " ".join(missing), "; ".join(reasons), note])
    print(p, counts)

out.close()
