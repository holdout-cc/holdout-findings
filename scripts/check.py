#!/usr/bin/env python3
"""Consistency check for this repository.

Checks that:
  - findings.json has the fields update_status.py writes, each status follows from the record
    (status_of), and the totals match the records;
  - issues.txt and findings.json list the same issues;
  - every record's finding folder exists, every folder under findings/ belongs to a record, and
    each finding README's title, Issue, Commit, Environment, Pattern and Severity lines match the
    record, and its Files section lists exactly the files in the folder;
  - the generated blocks in README.md and the status line of each finding README are what
    update_status.py would write from findings.json (on the date they show).

  - findings.json, README.md and the finding READMEs name no repository that GitHub does not
    confirm as public (read-only `gh api` GETs; this part needs network and an authenticated `gh`).

Usage, from the repository root: python scripts/check.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_status as us  # noqa: E402

STATUSES = ("open", "acknowledged", "fixed", "closed")


def line(text, key):
    m = re.search(rf"^- {key}: (.*)$", text, re.M)
    return m.group(1) if m else None


def problems(root, public=None):
    """All problems found. `public(owner, name)` says whether a repository is public; by default it asks
    GitHub (read-only), so the check needs an authenticated `gh` and network."""
    root = Path(root)
    out = []
    data = json.loads((root / "findings.json").read_text(encoding="utf-8"))
    records = data["issues"]
    # findings.json, the README and the finding READMEs are published: no repository named in them may be
    # non-public (for example a private repository whose pull request cross-references an issue).
    texts = {"findings.json": data, "README.md": (root / "README.md").read_text(encoding="utf-8")}
    for readme in sorted((root / "findings").glob("*/README.md")):
        texts[str(readme.relative_to(root))] = readme.read_text(encoding="utf-8")
    for name, obj in texts.items():
        try:
            if us.non_public_urls(obj, public):
                out.append(f"{name}: names a repository that GitHub does not confirm as public")
        except RuntimeError as err:
            out.append(f"{name}: {err}")
    for r in records:
        where = r.get("url", "?")
        if set(r) != set(us.FIELDS):
            out.append(f"{where}: fields differ from update_status.FIELDS: "
                       f"missing {sorted(set(us.FIELDS) - set(r))}, extra {sorted(set(r) - set(us.FIELDS))}")
            continue
        if r["status"] not in STATUSES:
            out.append(f"{where}: unknown status {r['status']!r}")
        elif r["status"] != us.status_of(r):
            out.append(f"{where}: status {r['status']!r} but the record gives {us.status_of(r)!r}")
        if r["severity"] not in (*us.SEVERITIES, None):
            out.append(f"{where}: severity {r['severity']!r}")
        if r["needs_writeup"]:
            out.append(f"{where}: still needs a write-up (finding folder and fields)")
        for slug in r["pattern_slugs"]:
            if not re.fullmatch(r"\d{2}-[a-z0-9-]+", slug):
                out.append(f"{where}: malformed pattern slug {slug!r}")
    if records != sorted(records, key=us.sort_key):
        out.append("findings.json: records are not in update_status.sort_key order")
    if data["totals"] != us.totals(records):
        out.append("findings.json: totals do not match the records")

    issues_txt = root / "issues.txt"
    listed = []
    for raw in issues_txt.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if raw and not raw.startswith("#"):
            listed.append(raw.rstrip("/"))
    urls = [r["url"] for r in records]
    if len(set(listed)) != len(listed):
        out.append("issues.txt: duplicate URLs")
    if set(listed) != set(urls):
        out.append(f"issues.txt and findings.json differ: only in issues.txt {sorted(set(listed) - set(urls))}, "
                   f"only in findings.json {sorted(set(urls) - set(listed))}")

    folders = {p.name for p in (root / "findings").iterdir() if p.is_dir()}
    used = set()
    for r in records:
        if not r["finding_folder"]:
            if not r["needs_writeup"]:
                out.append(f"{r['url']}: no finding_folder")
            continue
        folder = root / r["finding_folder"]
        used.add(folder.name)
        readme = folder / "README.md"
        if not readme.is_file():
            out.append(f"{r['finding_folder']}: no README.md")
            continue
        text = readme.read_text(encoding="utf-8")
        name = r["finding_folder"]
        if text.splitlines()[0] != f"# {r['title']}":
            out.append(f"{name}: title differs from the issue title")
        if line(text, "Issue") != f"[{r['org']}/{r['repo']}#{r['number']}]({r['url']})":
            out.append(f"{name}: Issue line does not link {r['url']}")
        commit = re.fullmatch(r"\[`([0-9a-f]{7,40})`\]\(https://github\.com/([\w.-]+)/([\w.-]+)/tree/([0-9a-f]{40})\) "
                              r"\(`([0-9a-f]{40})`\)", line(text, "Commit") or "")
        if not commit or commit.group(4) != commit.group(5) or not commit.group(5).startswith(commit.group(1)) \
                or (commit.group(2), commit.group(3)) != (r["org"], r["repo"]):
            out.append(f"{name}: malformed Commit line")
        for key, want in (("Environment", r["environment"]), ("Pattern", ", ".join(r["pattern_tags"])),
                          ("Severity", r["severity"] or "not yet rated")):
            if line(text, key) != want:
                out.append(f"{name}: {key} line {line(text, key)!r} != findings.json {want!r}")
        files_section = re.search(r"^## Files\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        listed_files = set(re.findall(r"^- `([^`]+)`", files_section.group(1), re.M)) if files_section else set()
        present = {p.name for p in folder.iterdir()} - {"README.md"}
        if listed_files != present:
            out.append(f"{name}: Files section lists {sorted(listed_files)} but the folder has {sorted(present)}")
    for extra in sorted(folders - used):
        out.append(f"findings/{extra}: not referenced by findings.json")

    readme_text = (root / "README.md").read_text(encoding="utf-8")
    m = re.search(r"Status as of (\d{4}-\d{2}-\d{2})", readme_text)
    if not m:
        out.append("README.md: no 'Status as of' date")
        return out
    today = m.group(1)
    if not data["generated_at"].startswith(today):
        out.append(f"README.md status date {today} differs from generated_at {data['generated_at']}")
    try:
        expected = us.render_readme(readme_text, records, data["totals"], today, root)
    except SystemExit as err:
        out.append(str(err))
    else:
        if expected != readme_text:
            out.append("README.md: generated blocks differ from findings.json (run scripts/update_status.py)")
    for r in records:
        if not r["finding_folder"]:
            continue
        readme = root / r["finding_folder"] / "README.md"
        if readme.is_file():
            body = readme.read_text(encoding="utf-8")
            if us.render_finding(body, r, today) != body:
                out.append(f"{r['finding_folder']}: status line differs from findings.json")
    return out


def main():
    found = problems(us.ROOT)
    for p in found:
        print(p)
    print(f"{len(found)} problem(s)" if found else "ok: findings.json, issues.txt, README.md and findings/ agree")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
