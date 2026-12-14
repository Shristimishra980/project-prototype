import csv
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

GH = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.IGNORECASE)
NOT_REPO_OWNERS = {"sponsors", "orgs", "features", "marketplace", "topics", "apps"}
PRIORITY = ["source", "sourcecode", "code", "repository", "repo", "github", "homepage", "home"]
OTHER_HOSTS = ["gitlab", "sourceforge", "codeberg", "bitbucket", "heptapod", "sr.ht", "launchpad"]

def key_norm(k):
    return re.sub(r"[^a-z]", "", k.lower())

def find_github(url):
    m = GH.search(url or "")
    if not m:
        return None
    owner, name = m.group(1), m.group(2)
    if name.lower().endswith(".git"):
        name = name[:-4]
    if owner.lower() in NOT_REPO_OWNERS or not name:
        return None
    return owner + "/" + name

def pick(info):
    urls = dict(info.get("project_urls") or {})
    if info.get("home_page"):
        urls.setdefault("home_page", info["home_page"])
    ordered = sorted(urls.items(), key=lambda kv: PRIORITY.index(key_norm(kv[0])) if key_norm(kv[0]) in PRIORITY else len(PRIORITY))
    found = []
    for k, u in ordered:
        repo = find_github(u)
        if repo and repo.lower() not in [f.lower() for _, f in found]:
            found.append((k, repo))
    if found:
        note = "" if len(found) == 1 else "other github links: " + " ".join(f for _, f in found[1:])
        return found[0][1], found[0][0], "", note
    other = ""
    for k, u in ordered:
        if any(h in (u or "").lower() for h in OTHER_HOSTS):
            other = u
            break
    reason = "code not on github" if other else "no github link on pypi"
    return "", "", reason, other

def fetch(name):
    req = urllib.request.Request("https://pypi.org/pypi/" + name + "/json", headers={"User-Agent": "lfx-prototype"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["info"]

def main():
    names = set()
    for f in Path("runtime").glob("*-requirements.txt"):
        for line in f.read_text().split():
            names.add(line.split("==")[0])
    with open("runtime/no_exact_version.csv") as f:
        for row in csv.DictReader(f):
            names.add(row["package"])
    out = open("data/repos.csv", "w", newline="")
    w = csv.writer(out)
    w.writerow(["package", "repo", "found_in", "missing_reason", "note"])
    counts = {"found": 0, "missing": 0}
    for name in sorted(names):
        try:
            repo, key, reason, note = pick(fetch(name))
        except urllib.error.HTTPError as e:
            repo, key, reason, note = "", "", "pypi error " + str(e.code), ""
        w.writerow([name, repo, key, reason, note])
        counts["found" if repo else "missing"] += 1
        if not repo:
            print("missing:", name, "|", reason, "|", note)
        time.sleep(0.1)
    out.close()
    print("packages:", len(names), "found:", counts["found"], "missing:", counts["missing"])

if __name__ == "__main__":
    main()
