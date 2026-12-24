"""Collect public event links. Never follow external links or log in."""
import argparse
import json
import re
import sys
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from zoneinfo import ZoneInfo

SITES = {
    "AIEventNow": ("https://aieventnow.com/city/{}/", "/e/"),
    "联谱": ("https://lianpu.com/city/{}", "/event/"),
    "WaytoAGI": ("https://events.waytoagi.com/", "/events/"),
}
CITIES = {"shanghai": "上海", "hangzhou": "杭州"}


class Links(HTMLParser):
    def __init__(self, base, prefix):
        super().__init__()
        self.base, self.prefix = base, prefix
        self.active, self.labels = None, {}
        self.title, self.in_title = "", False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag != "a":
            return
        self.active = None
        link = urlsplit(urljoin(self.base, dict(attrs).get("href") or ""))
        if (link.scheme == "https" and link.netloc == urlsplit(self.base).netloc
                and link.path.startswith(self.prefix) and link.path[len(self.prefix):].strip("/")):
            self.active = "https://" + link.netloc + link.path
            self.parts = []

    def handle_data(self, text):
        if self.active:
            self.parts.append(text)
        if self.in_title:
            self.title += text

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.active:
            label = " ".join(" ".join(self.parts).split())
            if len(label) > len(self.labels.get(self.active, "")):
                self.labels[self.active] = label[:400]
            self.active = None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read(url):
    with build_opener(NoRedirect()).open(Request(url), timeout=15) as response:
        return response.read(5000000).decode("utf-8", "replace")


def scan(fetch=read):
    rows, coverage = {}, []
    for site, (template, prefix) in SITES.items():
        for slug, city in CITIES.items() if "{}" in template else [("", "")]:
            url = template.format(slug)
            result = {"site": site, "page": url, "count": 0}
            coverage.append(result)
            try:
                parser = Links(url, prefix)
                parser.feed(fetch(url))
                parser.close()
                if re.search("登录|验证码|安全验证|captcha|access denied|just a moment", parser.title, re.I):
                    raise PermissionError("需要验证")
                if not parser.labels:
                    raise ValueError("未解析到列表，不能推断为零场")
            except Exception as exc:
                result["error"] = str(exc)[:140]
                break
            result["count"] = len(parser.labels)
            for link, label in parser.labels.items():
                if not city and not any(c in label for c in CITIES.values()):
                    continue
                rows[link] = dict(site=site, city_hint=city, url=link, text=label, verified=False)
    return {"checked": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
            "coverage": coverage, "candidates": list(rows.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--previous", type=Path, help="previous discovery JSON")
    args = cli.parse_args()
    result = scan()
    if args.previous:
        known = {e["url"] for e in json.loads(args.previous.read_text(encoding="utf8"))["candidates"]}
        for e in result["candidates"]:
            e["new_link"] = e["url"] not in known
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["candidates"]:
        sys.exit(2)
