Hidden dependency risk in five Python projects

This is a small prototype for the OpenSSF BEAR mentorship. It asks one question. How much risk sits in the packages a project depends on, and not in its own code?

What I did

I picked five Python projects. Two are libraries, pydantic and textual. Three are apps, posting, jrnl and aider.

I read each lockfile and kept only the runtime packages. These are the packages a user gets with pip install. I left out test and dev tools.

I made an SBOM for each project with Syft. I checked that each SBOM had the same number of packages as the lockfile. Then I checked each package version for known vulnerabilities with osv-scanner.

I found the GitHub repo of each package from its PyPI page. Then I got the OpenSSF Scorecard score of each repo from the Scorecard API. Last, I joined everything into one table and counted the results.

I call a dependency weak if its repo has a Scorecard score below 5. I picked this line myself, so I also checked a line of 4. I call a dependency risky if it has at least one known vulnerability or is weak.

Results

    Project   Type     Own score  Deps  With vulns  Weak below 5  Weak below 4  Risky  Missing
    pydantic  library  6.8        3     0           0 of 2        0 of 2        0      1
    textual   library  4.2        9     1           2 of 9        1 of 9        3      0
    posting   app      missing    52    7           16 of 36      9 of 36       23     16
    jrnl      app      4          27    0           11 of 22      5 of 22       11     5
    aider     app      missing    108   17          28 of 87      13 of 87      43     23

The weak columns only count dependencies that have a score. For example, 2 of 9 means 2 are weak out of the 9 that have a score.

The three apps carry much more hidden risk than the two libraries. About 4 in 10 of their dependencies are risky.

jrnl has no known vulnerabilities in its dependencies. But 11 of its 22 scored dependencies are weak. Looking only at vulnerabilities would miss this.

posting and aider have no Scorecard score of their own. Their dependencies still show clear risk.

With a line of 4, the weak counts drop by about half. posting and jrnl still have the highest share of weak dependencies, and pydantic still has none.

Shared dependencies

34 dependencies appear in two or more of the five projects. Some of them are weak or have known vulnerabilities.

mdurl is in 4 projects and has a score of 3.4.

pygments is also in 4 projects. Version 2.19.2 has a known vulnerability, and textual, posting and aider use it. jrnl uses version 2.20.0, which has none.

pyperclip has a score of 2.6 and six has a score of 3.7. Each of them is in 2 projects.

The full list is in results/shared.csv.

Missing data

I did not treat missing data as safe or as zero. I counted it on its own.

Version. 3 aider dependencies, numpy, scipy and audioop-lts, have no exact version in the lockfile. I could not check them for vulnerabilities.

Repo. 8 packages have no GitHub repo on PyPI. 3 are hosted somewhere else. jeepney is on GitLab, and ruamel-yaml and ruamel-yaml-clib are on SourceForge. The other 5 have no GitHub link on their PyPI page. I did not guess these repos.

Score. 32 of 144 repos have no Scorecard score. The Scorecard API only covers repos in its regular scan list. Some well known repos, such as pallets/click and certifi/python-certifi, are not in it.

Renamed repos. Scorecard keeps fastapi, typer and starlette under their old names. I used an old name only when GitHub confirmed that it points to the new one. These are listed in data/old_names.csv.

Limits

Five projects is a small sample. The results do not describe all Python projects.

I count vulnerabilities, not how serious they are. A small issue that only affects Windows counts the same as a serious one.

The vulnerability count depends on how old the lockfile is. aider pins older versions, so it shows more vulnerabilities. For example, pillow 12.1.1 has 61.

Some packages are only installed on one system. pywin32-ctypes is only for Windows and secretstorage is only for Linux. I still counted them for every project that lists them.

Scorecard measures the security habits of a repo. A low score does not prove that a package is unsafe.

pydantic-core lives inside the pydantic repo, so I treated it as part of pydantic and not as a dependency.

I collected the data on 14 December 2026. The Scorecard results are from late November 2026.

Fair reporting

A high count does not mean a project team is careless. It mostly shows how many dependencies a project has and how old its pinned versions are.

I removed dev and test tools before counting. textual has 111 packages in its lockfile, but only 9 are runtime. Counting all of them would make textual look much worse than it is.

I show missing data next to every result, so the reader can see what was not checked.

How to run

You need Python 3.11 or newer, uv, syft, osv-scanner and the gh CLI. Clone the five projects into ~/lfx/clones at the commits listed in projects.csv. Then run these commands from this folder.

    python scripts/runtime_list.py
    for p in pydantic textual posting jrnl aider; do syft scan "file:runtime/$p-requirements.txt" -q -o "cyclonedx-json=sbom/$p.cdx.json"; done
    for p in pydantic textual posting jrnl aider; do osv-scanner scan -L "sbom/$p.cdx.json" --format json --output "osv/$p.json"; done
    python scripts/find_repos.py
    python scripts/scorecard.py
    python scripts/combine.py
    python scripts/analyze.py

OSV, PyPI and Scorecard do not need a token. The scorecard script uses gh to check renamed repos, so you need to log in once with gh auth login.

Files

projects.csv has the five projects and the commit I used. The runtime folder has the runtime package lists. The sbom folder has the SBOM files. The osv folder has the osv-scanner results. The data folder has the repos, the scores and the joined table. The results folder has summary.csv and shared.csv.
