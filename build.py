#!/usr/bin/env python3
"""Builds the GoFollow help, privacy and terms pages from content/<lang>.json.

    python3 build.py          write the pages, then check them
    python3 build.py --check  only check: content, up-to-date pages, HTML, links

Standard library only. Every content file present becomes one language.
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
BASE_URL = "https://w2ony.github.io/gofollow-site"
DEFAULT = "en"
PAGES = ["support", "privacy", "terms"]

# One date for every language. Change it whenever the meaning of a page changes.
UPDATED = "2026-12-26"
# Same operator and contact as the owner's other public sites.
OPERATOR = "Wang Yunzhao"
EMAIL = "soyisoftwaretech@gmail.com"

# Order of the language switcher. A language appears once its content file exists.
LANGUAGES = {
    "en": "English", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ja": "日本語", "ko": "한국어",
    "es": "Español", "pt-BR": "Português (Brasil)", "fr": "Français", "de": "Deutsch", "it": "Italiano",
    "nl": "Nederlands", "da": "Dansk", "nb": "Norsk bokmål", "sv": "Svenska", "fi": "Suomi",
    "pl": "Polski", "cs": "Čeština", "sk": "Slovenčina", "hu": "Magyar", "ro": "Română",
    "hr": "Hrvatski", "bg": "Български", "ru": "Русский", "uk": "Українська", "el": "Ελληνικά",
    "tr": "Türkçe", "ar": "العربية", "id": "Bahasa Indonesia", "vi": "Tiếng Việt", "th": "ไทย",
}
RTL = {"ar"}

# The only link targets allowed in content: [text](key)
LINKS = {
    "support": "support.html", "privacy": "privacy.html", "terms": "terms.html",
    "eula": "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/",
    "refund": "https://reportaproblem.apple.com",
    "apple-privacy": "https://www.apple.com/legal/privacy/",
    "rates": "https://www.exchangerate-api.com",
    "github-privacy": "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement",
}

COMMON_KEYS = {"nav_label", "languages_label", "updated", "translation_note", "operator", "email", "reply", "footer"}

# Graphite colours from the app's Palette.swift
STYLE = """
:root { color-scheme: light dark; --paper: #fff; --group: #f4f5f6; --ink: #171a1d; --muted: #575d64; --rule: #e7e9eb; --bar: #2b3036; --bar-ink: #fff; }
@media (prefers-color-scheme: dark) { :root { --paper: #090a0b; --group: #16181a; --ink: #f1f3f5; --muted: #abb1b8; --rule: #25282b; --bar: #1a1c1f; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.65 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif; -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
:lang(zh-Hans) { font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif; }
:lang(zh-Hant) { font-family: -apple-system, "PingFang HK", "PingFang TC", "Microsoft JhengHei", "Noto Sans CJK TC", sans-serif; }
:lang(ja) { font-family: -apple-system, "Hiragino Sans", "Yu Gothic", "Noto Sans CJK JP", sans-serif; }
:lang(ko) { font-family: -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans CJK KR", sans-serif; word-break: keep-all; }
:lang(zh) { text-autospace: normal; }
header { background: var(--bar); color: var(--bar-ink); padding: 22px 0; }
.inner, main, footer { max-width: 680px; margin: 0 auto; }
.inner { padding: 0 20px; }
header p { margin: 0; font-size: 14px; opacity: .8; }
h1 { margin: 2px 0 0; font-size: 24px; line-height: 1.3; font-weight: 650; }
main { padding: 16px 20px 24px; }
h2 { font-size: 18px; line-height: 1.4; font-weight: 650; margin: 30px 0 6px; }
p { margin: 8px 0; }
p, li { text-wrap: pretty; overflow-wrap: break-word; }
ul { margin: 8px 0; padding-inline-start: 1.25em; }
li { margin: 6px 0; }
.meta { color: var(--muted); font-size: 14px; }
.contact { background: var(--group); border-radius: 14px; padding: 12px 16px; list-style: none; }
a { color: inherit; text-decoration: underline; text-underline-offset: 3px; }
a:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; border-radius: 3px; }
nav { margin-top: 28px; padding-top: 12px; border-top: 1px solid var(--rule); font-size: 14px; }
nav + nav { margin-top: 12px; }
nav a { display: inline-block; padding: 7px 0; margin-inline-end: 16px; white-space: nowrap; }
nav a[aria-current] { text-decoration: none; font-weight: 650; }
footer { padding: 0 20px 44px; font-size: 13px; color: var(--muted); }
""".strip()


class ContentError(Exception):
    pass


# MARK: content

def load():
    found = {}
    for path in CONTENT.glob("*.json"):
        if path.stem not in LANGUAGES:
            raise ContentError(f"{path.name}: unknown language code")
        try:
            found[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise ContentError(f"{path.name}: {error}")
    if DEFAULT not in found:
        raise ContentError(f"content/{DEFAULT}.json is missing")
    return {code: found[code] for code in LANGUAGES if code in found}


def shape(text):
    """What a translation must keep: link targets and the number of bold parts."""
    return sorted(re.findall(r"\]\(([^)]*)\)", text)), len(re.findall(r"\*\*.+?\*\*", text))


def content_problems(data):
    problems = []

    def text(where, value, model=None):
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{where}: empty or not text")
            return
        for key in shape(value)[0]:
            if key not in LINKS:
                problems.append(f"{where}: unknown link ({key})")
        if re.search(r"[<>]", value):
            problems.append(f"{where}: HTML is not allowed")
        if model is not None and shape(value) != shape(model):
            problems.append(f"{where}: links or bold parts differ from {DEFAULT}.json")

    english = data[DEFAULT]
    for code, item in data.items():
        if set(item) != {"lang", "app", "common", *PAGES}:
            problems.append(f"{code}: top-level keys are {sorted(item)}")
            continue
        if item["lang"] != code:
            problems.append(f"{code}: lang is {item['lang']}")
        expected = "够追" if code.startswith("zh") else "GoFollow"
        if item["app"] != expected:
            problems.append(f"{code}: app must be {expected}")
        if set(item["common"]) != COMMON_KEYS:
            problems.append(f"{code}.common: keys differ")
        for key, value in item["common"].items():
            # Only the governing language leaves this empty
            if key == "translation_note" and code == "zh-Hans" and value == "":
                continue
            text(f"{code}.common.{key}", value)
        if "{date}" not in item["common"].get("updated", ""):
            problems.append(f"{code}.common.updated: {{date}} is missing")
        for page in PAGES:
            here, model = item[page], english[page]
            text(f"{code}.{page}.title", here.get("title"))
            text(f"{code}.{page}.description", here.get("description"))
            if len(here["sections"]) != len(model["sections"]):
                problems.append(f"{code}.{page}: {len(here['sections'])} sections, {DEFAULT} has {len(model['sections'])}")
                continue
            for number, (section, other) in enumerate(zip(here["sections"], model["sections"]), 1):
                where = f"{code}.{page}.section {number}"
                if ("heading" in section) != ("heading" in other):
                    problems.append(f"{where}: heading differs")
                if "heading" in section:
                    text(f"{where}.heading", section["heading"])
                if len(section["body"]) != len(other["body"]):
                    problems.append(f"{where}: {len(section['body'])} blocks, {DEFAULT} has {len(other['body'])}")
                    continue
                for index, (block, block2) in enumerate(zip(section["body"], other["body"]), 1):
                    if isinstance(block, list) != isinstance(block2, list) or (isinstance(block, list) and len(block) != len(block2)):
                        problems.append(f"{where}, block {index}: list differs")
                    elif isinstance(block, list):
                        for a, b in zip(block, block2):
                            text(f"{where}, block {index}", a, b)
                    elif (block == "{contact}") != (block2 == "{contact}"):
                        problems.append(f"{where}, block {index}: {{contact}} differs")
                    else:
                        text(f"{where}, block {index}", block, block2)
    return problems


# MARK: pages

def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{LINKS[m[2]]}">{m[1]}</a>', text)


def contact(common):
    def label(key):
        # A full-width colon already has its own space
        return inline(common[key]) + ("" if common[key].endswith("：") else " ")

    return "\n".join([
        '<ul class="contact">',
        f"<li>{label('operator')}<bdi>{OPERATOR}</bdi></li>",
        f"<li>{label('email')}<a href=\"mailto:{EMAIL}\"><bdi>{EMAIL}</bdi></a></li>",
        "</ul>",
        f"<p>{inline(common['reply'])}</p>",
    ])


def block(value, common):
    if isinstance(value, list):
        return "<ul>\n" + "\n".join(f"<li>{inline(item)}</li>" for item in value) + "\n</ul>"
    return contact(common) if value == "{contact}" else f"<p>{inline(value)}</p>"


def render(data, code, page, at_root):
    item, common = data[code], data[code]["common"]
    this = item[page]
    up = "" if at_root else "../"
    direction = ' dir="rtl"' if code in RTL else ""
    title = html.escape(f"{this['title']} · {item['app']}", quote=False)
    description = html.escape(this["description"])
    body = []
    if page != "support":
        date = f'<time datetime="{UPDATED}">{UPDATED}</time>'
        body.append(f'<p class="meta">{inline(common["updated"]).replace("{date}", date)}</p>')
        if common["translation_note"]:
            body.append(f'<p class="meta">{inline(common["translation_note"])}</p>')
    for section in this["sections"]:
        if "heading" in section:
            body.append(f"<h2>{inline(section['heading'])}</h2>")
        body += [block(value, common) for value in section["body"]]

    def current(is_current):
        return ' aria-current="page"' if is_current else ""

    pages = "\n".join(f'<a href="{name}.html"{current(name == page)}>{inline(item[name]["title"])}</a>' for name in PAGES)
    languages = "\n".join(f'<a href="{up}{other}/{page}.html" hreflang="{other}" lang="{other}"{current(other == code)}>{LANGUAGES[other]}</a>' for other in data)
    alternates = "\n".join(f'<link rel="alternate" hreflang="{other}" href="{BASE_URL}/{other}/{page}.html">' for other in data)
    content = "\n".join(body)
    return f"""<!DOCTYPE html>
<html lang="{code}"{direction}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{BASE_URL}/{code}/{page}.html">
{alternates}
<link rel="alternate" hreflang="x-default" href="{BASE_URL}/{DEFAULT}/{page}.html">
<link rel="icon" href="data:,">
<style>
{STYLE}
</style>
</head>
<body>
<header><div class="inner"><p>{html.escape(item['app'])}</p><h1>{inline(this['title'])}</h1></div></header>
<main>
{content}
<nav aria-label="{html.escape(common['nav_label'])}">
{pages}
</nav>
<nav aria-label="{html.escape(common['languages_label'])}">
{languages}
</nav>
</main>
<footer>{inline(common['footer'])}</footer>
</body>
</html>
"""


def render_index(data):
    """Opens the help page in the browser's language, English when there is none."""
    links = "\n".join(f'<li><a href="{code}/support.html" lang="{code}" hreflang="{code}">{LANGUAGES[code]}</a></li>' for code in data)
    return f"""<!DOCTYPE html>
<html lang="{DEFAULT}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GoFollow</title>
<link rel="canonical" href="{BASE_URL}/{DEFAULT}/support.html">
<link rel="icon" href="data:,">
<style>
{STYLE}
</style>
<script>
(function () {{
  var codes = {json.dumps(list(data))};
  function match(tag) {{
    tag = tag.toLowerCase();
    var base = tag.split("-")[0];
    if (base === "zh" || base === "yue") {{
      base = /hant|-tw|-hk|-mo/.test(tag) || (base === "yue" && !/hans|-cn/.test(tag)) ? "zh-hant" : "zh-hans";
      // One Chinese page is better than an English one
      return find(base) || find("zh-hans");
    }}
    base = {{ no: "nb", nn: "nb", "in": "id", pt: "pt-br" }}[base] || base;
    return find(base);
  }}
  function find(code) {{
    return codes.filter(function (item) {{ return item.toLowerCase() === code; }})[0];
  }}
  var wanted = navigator.languages || [navigator.language || "{DEFAULT}"], code;
  for (var i = 0; i < wanted.length && !code; i++) code = match(wanted[i]);
  location.replace((code || "{DEFAULT}") + "/support.html");
}})();
</script>
<noscript><meta http-equiv="refresh" content="0; url={DEFAULT}/support.html"></noscript>
</head>
<body>
<header><div class="inner"><h1>GoFollow</h1></div></header>
<main>
<ul>
{links}
</ul>
</main>
</body>
</html>
"""


def outputs(data):
    files = {"index.html": render_index(data), ".nojekyll": ""}
    for page in PAGES:
        files[f"{page}.html"] = render(data, DEFAULT, page, at_root=True)
        for code in data:
            files[f"{code}/{page}.html"] = render(data, code, page, at_root=False)
    return files


# MARK: checks

class Page(HTMLParser):
    """Reports unbalanced tags, duplicate ids, anything loaded from elsewhere, and collects links."""
    VOID = {"meta", "link", "br", "img", "hr", "input"}
    LOADS = {"img", "iframe", "video", "audio", "source", "object", "embed"}

    def __init__(self, name, source):
        super().__init__()
        self.name, self.stack, self.links, self.problems, self.ids, self.seen = name, [], [], [], set(), []
        self.feed(source)
        self.close()
        if self.stack:
            self.problems.append(f"{name}: not closed: {self.stack}")
        for tag in ["title", "h1", "main"]:
            if self.seen.count(tag) != 1:
                self.problems.append(f"{name}: {self.seen.count(tag)} <{tag}>")

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.seen.append(tag)
        if len(values) != len(attrs):
            self.problems.append(f"{self.name}: repeated attribute on <{tag}>")
        if tag not in self.VOID:
            self.stack.append(tag)
        if tag in self.LOADS or "src" in values:
            self.problems.append(f"{self.name}: <{tag}> loads another file")
        if tag == "link" and values.get("rel") not in ("canonical", "alternate") and values.get("href") != "data:,":
            self.problems.append(f"{self.name}: <link> loads another file")
        if tag == "a":
            self.links.append(values.get("href") or "")
        if "id" in values:
            if values["id"] in self.ids:
                self.problems.append(f"{self.name}: repeated id {values['id']}")
            self.ids.add(values["id"])

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.problems.append(f"{self.name}: </{tag}> does not match")


def page_problems(files):
    problems = []
    if re.search(r"@import|url\(", STYLE):
        problems.append("The style loads another file")
    for name, source in files.items():
        if not name.endswith(".html"):
            continue
        page = Page(name, source)
        problems += page.problems
        if re.search(r"\]\(|\*\*|\{(date|contact)\}", re.sub(r"<script>.*?</script>", "", source, flags=re.S)):
            problems.append(f"{name}: markup left in the text")
        for link in page.links:
            if link.startswith("https://") or link == f"mailto:{EMAIL}":
                continue
            target = (ROOT / name).parent.joinpath(link).resolve()
            if link.startswith("http:") or not target.is_relative_to(ROOT) or str(target.relative_to(ROOT)) not in files:
                problems.append(f"{name}: broken link {link!r}")
    return problems


def main():
    only_check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not only_check:
        sys.exit(__doc__)
    try:
        data = load()
        problems = content_problems(data)
        if problems:
            raise ContentError("\n".join(problems))
        files = outputs(data)
    except ContentError as error:
        sys.exit(f"Nothing was written.\n{error}")
    if not only_check:
        for name, source in files.items():
            (ROOT / name).parent.mkdir(exist_ok=True)
            (ROOT / name).write_text(source, encoding="utf-8")
    problems = page_problems(files)
    for name, source in files.items():
        path = ROOT / name
        if not path.exists() or path.read_text(encoding="utf-8") != source:
            problems.append(f"{name}: out of date, run build.py")
    for path in ROOT.glob("*/*.html"):
        if str(path.relative_to(ROOT)) not in files:
            problems.append(f"{path.relative_to(ROOT)}: no content file for this page, delete it")
    if problems:
        sys.exit("\n".join(problems))
    missing = [code for code in LANGUAGES if code not in data]
    print(f"OK: {len(data)} languages, {sum(name.endswith('.html') for name in files)} pages." + (f" Not translated yet: {' '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
