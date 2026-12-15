"""Fetching a page, validating input and extracting readable text (Playwright / requests + BeautifulSoup)."""
import json
import re
import subprocess
import sys
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# Playwright runs in a child process: this avoids the asyncio/event-loop problems
# that Streamlit + sync Playwright can hit on Windows.
_PW_SCRIPT = """
import sys, json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(user_agent=sys.argv[2])
    pg.goto(sys.argv[1], timeout=30000, wait_until="load")
    pg.wait_for_timeout(1500)
    print("@@JSON@@" + json.dumps({"html": pg.content(), "title": pg.title()}))
    b.close()
"""


class ExtractionError(Exception):
    pass


def validate_url(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        raise ExtractionError("Please enter a URL.")
    if " " in raw:
        raise ExtractionError("A URL cannot contain spaces.")
    if not re.match(r"^https?://", raw, re.I):
        local = re.match(r"^(localhost|127\.0\.0\.1)(:|/|$)", raw, re.I)
        raw = ("http://" if local else "https://") + raw
    p = urlparse(raw)
    host = p.hostname or ""
    if not host or not ("." in host or host == "localhost"):
        raise ExtractionError(f"'{raw}' is not a valid web address.")
    return raw


def _fetch_playwright(url):
    r = subprocess.run([sys.executable, "-c", _PW_SCRIPT, url, UA],
                       capture_output=True, text=True, timeout=75)
    for line in r.stdout.splitlines():
        if line.startswith("@@JSON@@"):
            return json.loads(line[8:])
    raise RuntimeError((r.stderr or "Playwright returned no output").strip().splitlines()[-1][:300])


def _fetch_requests(url):
    resp = requests.get(url, headers={"User-Agent": UA}, timeout=20)
    resp.raise_for_status()
    resp.encoding = resp.encoding or resp.apparent_encoding
    return {"html": resp.text, "title": ""}


def fetch_url(url: str, use_playwright: bool = True) -> dict:
    """Return {'html','title','method','warnings'} or raise ExtractionError."""
    url = validate_url(url)
    warnings = []
    if use_playwright:
        try:
            d = _fetch_playwright(url)
            d.update(method="Playwright (headless Chromium)", warnings=warnings, url=url)
            return d
        except Exception as e:  # fall back to plain HTTP
            warnings.append(f"Playwright unavailable or failed ({e}). Fell back to requests.")
    try:
        d = _fetch_requests(url)
    except requests.exceptions.RequestException as e:
        raise ExtractionError(f"Could not download the page: {e.__class__.__name__}: {str(e)[:200]}")
    d.update(method="requests (static HTML)", warnings=warnings, url=url)
    return d


def read_uploaded_html(data: bytes) -> dict:
    if not data or not data.strip():
        raise ExtractionError("The uploaded file is empty.")
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            html = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if not html.strip():
        raise ExtractionError("The uploaded file is empty.")
    return {"html": html, "title": "", "method": "Uploaded HTML file", "warnings": [], "url": "uploaded file"}


def extract_text(html: str) -> dict:
    """Return {'title','text','segments'} from raw HTML. Raises ExtractionError if no text."""
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript", "template", "svg"]):
        t.decompose()
    # surface text that lives in attributes (buttons, placeholders, alt text)
    for el in soup.find_all(["input", "img", "button"]):
        extra = el.get("value") or el.get("placeholder") or el.get("alt") or el.get("aria-label")
        if extra and el.name != "img" and el.get("type") not in ("checkbox", "radio", "hidden"):
            el.append(f" {extra} ")
    title = soup.title.get_text(strip=True) if soup.title else ""
    text = soup.get_text("\n")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.split("\n")]
    text = "\n".join(ln for ln in lines if ln)
    if len(text) < 20:
        raise ExtractionError("No readable text found (page may be empty or rendered only by JavaScript).")
    return {"title": title, "text": text, "segments": split_segments(text)}


def split_segments(text: str, max_len: int = 400) -> list:
    seen, out = set(), []
    for ln in text.split("\n"):
        parts = [ln] if len(ln) <= 160 else re.split(r"(?<=[.!?])\s+", ln)
        for p in parts:
            p = p.strip()
            if 3 <= len(p) <= max_len and p.lower() not in seen:
                seen.add(p.lower())
                out.append(p)
    return out
