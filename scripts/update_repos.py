import html
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
import pathlib
import re
import urllib.request

owner = "jussivirkkala-labs"
repos = []
page = 1
while True:
    url = f"https://api.github.com/orgs/{owner}/repos?type=public&per_page=100&page={page}"
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "labs-portal",
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        batch = json.load(response)
    if not isinstance(batch, list):
        raise RuntimeError("Unexpected API response")
    repos.extend(r for r in batch if r.get("visibility") == "public" and not r.get("private"))
    if len(batch) < 100:
        break
    page += 1
lines = []
for r in sorted(repos, key=lambda r: (0 if r["name"].casefold() == f"{owner}.github.io" else 1 if r["name"].casefold() == "test" else 2, r["name"].casefold())):
    name = html.escape(r["name"])
    from urllib.parse import quote
    root = f"https://{owner}.github.io/"
    pages = root if r["name"].casefold() == f"{owner}.github.io" else root + quote(r["name"], safe="") + "/"
    url = html.escape(pages, quote=True)
    source_url = html.escape(r["html_url"], quote=True)
    lines.append(f'<li><a href="{url}">{name}</a> <p><a href="{source_url}">Lähdekoodi</a></p></li>')
path = pathlib.Path("index.html")
source = path.read_text(encoding="utf-8")
updated, count = re.subn(r"<!-- REPOS START -->.*?<!-- REPOS END -->",
    lambda _: "<!-- REPOS START -->\n" + "\n".join(lines) + "\n<!-- REPOS END -->",
    source, flags=re.S)
if count != 1:
    raise RuntimeError("Repository list markers missing or duplicated")
stamp = datetime.now(ZoneInfo("Europe/Helsinki")).strftime("%d.%m.%Y %H:%M %Z")
updated, timestamp_count = re.subn(r'(<span id="last-update">).*?(</span>)',
    lambda m: m.group(1) + "Viimeksi päivitetty: " + stamp + m.group(2), updated, flags=re.S)
if timestamp_count != 1:
    raise RuntimeError("Last-update marker missing or duplicated")
if source != updated:
    path.write_text(updated, encoding="utf-8")
print(f"{len(lines)} public repositories")
