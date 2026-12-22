"""Refresh the "Lately" list in README.md from recent commits on public repos."""
import json, os, re, sys, urllib.error, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

USER, SHOW = "hitashikalra", 5
SKIP = {USER}  # the profile repo itself
API = os.environ.get("API", "https://api.github.com")

def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

rows = []
for repo in get(f"/users/{USER}/repos?type=owner&sort=pushed&per_page=30"):
    if repo["fork"] or repo["archived"] or repo["private"] or repo["name"] in SKIP:
        continue
    try:
        commits = get(f"/repos/{USER}/{repo['name']}/commits?per_page=10")
    except urllib.error.HTTPError as e:
        if e.code == 409:  # empty repo
            continue
        raise
    for c in commits:
        login = (c.get("author") or {}).get("login", "")
        text = c["commit"]["message"].splitlines()[0].strip()
        if login != USER or text.startswith("Merge "):
            continue
        day = datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        text = text if len(text) <= 80 else text[:77].rstrip() + "..."
        text = re.sub(r"([\\`*_<>\[\]|@#])", r"\\\1", text)
        rows.append((day, f"- {day:%b} {day.day}: [{repo['name']}]({repo['html_url']}), {text}"))
        break
    if len(rows) == SHOW:
        break

if not rows:
    sys.exit("No recent commits found, so README.md was left as it is.")
rows.sort(key=lambda r: r[0], reverse=True)

with open("README.md", encoding="utf-8") as f:
    old = f.read()
block = "<!-- lately:start -->\n" + "\n".join(r[1] for r in rows) + "\n<!-- lately:end -->"
new, n = re.subn(r"<!-- lately:start -->.*?<!-- lately:end -->", lambda _: block, old, flags=re.S)
if n != 1:
    sys.exit("README.md needs exactly one lately:start and lately:end pair.")
if new != old:
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(new)
print("Updated" if new != old else "Nothing new")
