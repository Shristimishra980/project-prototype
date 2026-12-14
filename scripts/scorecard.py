import csv
import json
import subprocess
import time
import urllib.error
import urllib.request

API = "https://api.securityscorecards.dev/projects/github.com/"

def get(repo):
    req = urllib.request.Request(API + repo, headers={"User-Agent": "lfx-prototype"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return 200, json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 2:
                return e.code, None
        except (urllib.error.URLError, TimeoutError) as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(e) or attempt == 2:
                raise
        time.sleep(2)

def github_name(repo):
    r = subprocess.run(["gh", "api", "repos/" + repo, "--jq", ".full_name"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None

def try_names(repo):
    code, data = get(repo)
    if code == 404 and repo != repo.lower():
        code, data = get(repo.lower())
        return code, data, repo.lower()
    return code, data, repo

def lookup(repo, old_names):
    code, data, used = try_names(repo)
    if code == 200:
        return used, data, "", ""
    if code != 404:
        return used, None, "api error " + str(code), ""
    current = github_name(repo)
    if current is None:
        return used, None, "repo not found on github", ""
    if current.lower() != repo.lower():
        code, data, used = try_names(current)
        if code == 200:
            return used, data, "", "github renamed " + repo + " to " + current
    old = old_names.get(repo.lower())
    if old and (github_name(old) or "").lower() == current.lower():
        code, data, used = try_names(old)
        if code == 200:
            return used, data, "", "score from old name " + old + " which github sends to " + current
    return used, None, "not in scorecard api (404)", ""

def main():
    old_names = {}
    with open("data/old_names.csv") as f:
        for row in csv.DictReader(f):
            old_names[row["repo"].lower()] = row["old_name"]
    repos = {}
    with open("projects.csv") as f:
        for row in csv.DictReader(f):
            repos.setdefault(row["repo"], set()).add("project:" + row["project"])
    with open("data/repos.csv") as f:
        for row in csv.DictReader(f):
            if row["repo"]:
                repos.setdefault(row["repo"], set()).add(row["package"])
    out = open("data/scorecard.csv", "w", newline="")
    w = csv.writer(out)
    w.writerow(["repo", "used_name", "score", "scorecard_date", "missing_reason", "note", "used_by"])
    raw = {}
    found = 0
    for repo in sorted(repos, key=str.lower):
        used, data, reason, note = lookup(repo, old_names)
        users = " ".join(sorted(repos[repo]))
        if data:
            found += 1
            raw[repo] = data
            w.writerow([repo, used, data.get("score"), (data.get("date") or "")[:10], "", note, users])
            if note:
                print("note:", repo, "|", note)
        else:
            print("missing:", repo, "|", reason)
            w.writerow([repo, used, "", "", reason, note, users])
        time.sleep(0.2)
    out.close()
    with open("data/scorecard_raw.json", "w") as f:
        json.dump(raw, f, indent=1)
    print("repos:", len(repos), "found:", found, "missing:", len(repos) - found)

if __name__ == "__main__":
    main()
