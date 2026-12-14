import csv
import re
import subprocess
import tomllib
from pathlib import Path

CLONES = Path.home() / "lfx" / "clones"
OUT = Path("runtime")

def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower().strip()

def parse_req(text):
    pins = set()
    skipped = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        req = line.split(";")[0].strip()
        if "==" in req:
            name, ver = req.split("==", 1)
            pins.add((norm(name.split("[")[0]), ver.strip()))
        else:
            skipped.append(line)
    return pins, skipped

def from_uv(folder):
    cmd = ["uv", "export", "--frozen", "--no-default-groups", "--no-emit-project",
           "--no-emit-workspace", "--no-hashes", "--no-annotate", "--no-header"]
    result = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, check=True)
    return parse_req(result.stdout)

def from_poetry(folder):
    data = tomllib.loads((folder / "poetry.lock").read_text())
    pins = set()
    skipped = []
    for p in data["package"]:
        if "main" in p.get("groups", []) and not p.get("optional", False):
            pins.add((norm(p["name"]), p["version"]))
        else:
            skipped.append(p["name"])
    return pins, skipped

OUT.mkdir(exist_ok=True)
with open("projects.csv") as f:
    rows = list(csv.DictReader(f))

missing = open(OUT / "no_exact_version.csv", "w", newline="")
writer = csv.writer(missing)
writer.writerow(["project", "package", "line_in_lockfile"])

for r in rows:
    folder = CLONES / r["project"]
    fmt = r["lock_format"]
    if fmt == "uv":
        pins, skipped = from_uv(folder)
    elif fmt.startswith("poetry"):
        pins, skipped = from_poetry(folder)
    else:
        pins, skipped = parse_req((folder / r["lockfile"]).read_text())
    path = OUT / (r["project"] + "-requirements.txt")
    with open(path, "w") as out:
        for name, ver in sorted(pins):
            print(name + "==" + ver, file=out)
    if not fmt.startswith("poetry"):
        for line in skipped:
            name = re.split(r"[<>=!~;\s\[]", line)[0]
            writer.writerow([r["project"], norm(name), line])
    print(r["project"], "runtime:", len(pins), "left out:", len(skipped), "first few left out:", skipped[:4])

missing.close()
