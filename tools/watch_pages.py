"""Visit each official page, compare its dates with the last visit, and report changes.

This never edits a listing. It writes data/pages.json and opens a GitHub issue for a person to review.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from datetime import date
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit, urlunsplit
from listings import ROOT, load

STORE = ROOT / "data" / "pages.json"
AGENT = "econ-opportunities-check/1.0 (+https://github.com/uswah/econ-opportunities)"
# Boards that change all the time. Check these by hand.
BOARDS = {"www.predoc.org", "econjobmarket.org", "idea.devecon.org", "www.jobs.ac.uk", "cepr.org",
          "www.globalsouthopportunities.com", "www.heysuccess.com", "www.scholars4dev.com", "pforphd.com",
          "catchthatscholarship.com", "www.globaladmissions.com", "universityresearcher.com"}
RECHECK_DAYS = 60
TITLE = "Weekly page check"

MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DATE = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}\b|\b{MONTH}\s+\d{{1,2}}\b|\b{MONTH}\s+20\d\d\b|\b\d{{1,2}}/\d{{1,2}}/20\d\d\b", re.I)
WORD = re.compile(r"appl|clos|open|deadline|due|submi|round|intake|commenc|expression|eligib", re.I)


class Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}
    INLINE = {"a", "b", "strong", "em", "i", "span", "sup", "sub", "u", "small", "abbr", "time", "mark"}

    def __init__(self):
        super().__init__()
        self.skip, self.parts = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag not in self.INLINE:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag not in self.INLINE:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(re.sub(r"\s+", " ", data))


def date_lines(html):
    """Lines that hold a date, where that line or a neighbour is about applying."""
    parser = Text()
    parser.feed(html)
    lines = [re.sub(r"\s+", " ", x).strip() for x in "".join(parser.parts).split("\n")]
    lines = [x for x in lines if x]
    kept = []
    for i, line in enumerate(lines):
        if DATE.search(line) and WORD.search(" ".join(lines[max(0, i - 1):i + 2])):
            line = line[:200]
            if line not in kept:
                kept.append(line)
    return kept[:40]


def allowed(url, cache):
    parts = urlsplit(url)
    root = f"{parts.scheme}://{parts.netloc}"
    if root not in cache:
        robots = urllib.robotparser.RobotFileParser()
        try:
            request = urllib.request.Request(root + "/robots.txt", headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=20) as reply:
                robots.parse(reply.read(200_000).decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as problem:
            robots.disallow_all = problem.code in (401, 403)
            robots.allow_all = not robots.disallow_all
        except (OSError, ValueError):
            robots.allow_all = True
        cache[root] = robots
    return cache[root].can_fetch(AGENT, url)


def fetch(url):
    parts = urlsplit(url)
    url = urlunsplit(parts._replace(path=quote(parts.path, safe="/%:@!$&'()*+,;=~-._")))
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        if "html" not in reply.headers.get("Content-Type", ""):
            raise ValueError("not a web page")
        return reply.read(3_000_000).decode(reply.headers.get_content_charset() or "utf-8", "replace")


def visit(rows, old, today, pause=2):
    pages, changed, failed = {}, [], []
    robots = {}
    for url in sorted({r["url"] for r in rows}):
        if urlsplit(url).netloc in BOARDS or urlsplit(url).path.lower().endswith(".pdf"):
            continue
        before = old.get(url, {})
        names = ", ".join(r["title"] for r in rows if r["url"] == url)
        try:
            if not allowed(url, robots):
                raise ValueError("the site asks automatic visitors to stay out")
            lines = date_lines(fetch(url))
        except (OSError, ValueError, LookupError) as problem:
            count = before.get("failed", 0) + 1
            pages[url] = {"lines": before.get("lines"), "failed": count}
            if count in (1, 4):
                failed.append((names, url, str(problem)[:120]))
            continue
        finally:
            time.sleep(pause)
        last = before.get("lines")
        pages[url] = {"lines": lines, "failed": 0}
        if last is not None and last != lines:
            changed.append((names, url, [x for x in last if x not in lines], [x for x in lines if x not in last]))
    return pages, changed, failed


def due(rows, today):
    old, passed = [], []
    for r in rows:
        if r["state"] == "closed":
            continue
        if r["closes"] and date.fromisoformat(r["closes"]) < today:
            passed.append(r)
        elif not r["checked"] or (today - date.fromisoformat(r["checked"])).days > RECHECK_DAYS:
            old.append(r)
    return old, passed


def plain(text):
    """Page text is shown as text only, never as formatting or a mention."""
    return text.replace("`", "'").replace("\n", " ")


def report(changed, failed, old, passed):
    out = []
    if changed:
        out.append("## Dates changed on the page\nOpen each page, then update the listing if needed.\n")
        for names, url, gone, added in changed:
            out.append(f"- [ ] **{names}**\n  {url}\n  ```diff")
            out += ["  - " + plain(x) for x in gone[:8]] + ["  + " + plain(x) for x in added[:8]]
            if not gone and not added:
                out.append("  (same dates in a different order)")
            out.append("  ```")
    if passed:
        out.append("\n## Closing date has passed\nMark as closed and fill in the usual window. Do not delete.\n")
        out += [f"- [ ] {r['title']}, {r['org']} ({r['closes']})" for r in passed]
    if old:
        out.append(f"\n## Not checked for {RECHECK_DAYS} days\n")
        out += [f"- [ ] {r['title']}, {r['org']}: {r['url']}" for r in old]
    if failed:
        out.append("\n## Could not be opened automatically\nCheck these by hand.\n")
        out += [f"- [ ] {names}: {url} ({plain(why)})" for names, url, why in failed]
    return "\n".join(out)[:60_000]


def github(method, path, body=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{path}",
        data=json.dumps(body).encode() if body else None,
        method=method,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json", "User-Agent": AGENT},
    )
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.load(reply)


def send(text):
    for issue in github("GET", "/issues?state=open&per_page=100"):
        if issue["title"] == TITLE and issue["user"]["login"] == "github-actions[bot]":
            github("POST", f"/issues/{issue['number']}/comments", {"body": text})
            return
    github("POST", "/issues", {"title": TITLE, "body": text})


def main():
    today = date.today()
    rows = load()
    saved = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    pages, changed, failed = visit(rows, saved.get("pages", {}), today)
    text = report(changed, failed, *due(rows, today))
    print(f"{len(pages)} pages visited, {len(changed)} changed, {len(failed)} new problems")
    if text:
        send(text) if os.environ.get("GITHUB_TOKEN") else print(text)
    STORE.parent.mkdir(exist_ok=True)
    STORE.write_text(json.dumps({"last_run": today.isoformat(), "pages": pages}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
