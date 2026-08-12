import os
import re
import urllib.request
from html.parser import HTMLParser
from . import loader
from . import guardrails
from . import vision
from . import llm
from . import prompts

TEMPLATE_FILE = "jd_format.txt"
SKIP_TAGS = {"script", "style", "head", "noscript"}


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip > 0:
            self.skip -= 1

    def handle_data(self, data):
        if self.skip == 0:
            text = data.strip()
            if text:
                self.parts.append(text)


def fetch_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    parser = TextExtractor()
    parser.feed(html)
    text = "\n".join(parser.parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def read_source(source):
    if source.startswith("http://") or source.startswith("https://"):
        return fetch_url(source)
    lower = source.lower()
    if lower.endswith(".pdf"):
        text = loader.read_pdf(source)
        if vision.is_low_text(text):
            text = vision.parse_pdf(source)
        return text
    return loader.read_file(source)


def load_template(base_dir="."):
    path = os.path.join(base_dir, TEMPLATE_FILE)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def normalize(source, base_dir="."):
    raw = read_source(source)
    if not raw.strip():
        raise RuntimeError("No text found in the source")
    clean = guardrails.neutralize(raw)
    template = load_template(base_dir)
    return llm.ask(prompts.FORMAT_JD.format(template=template, raw=clean))


def save(text, jobs_dir="jobs", filename=None):
    if not filename:
        m = re.search(r"JOB DESCRIPTION\s*\n\s*(.+)", text)
        title = m.group(1).strip() if m else "job"
        filename = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_") + ".txt"
    path = os.path.join(jobs_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path
