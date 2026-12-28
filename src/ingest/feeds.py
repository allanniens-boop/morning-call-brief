"""Lê RSS (sites) e Atom (canais do YouTube) com a biblioteca padrão."""
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen

from src.schemas.document import SAO_PAULO

ATOM = "{http://www.w3.org/2005/Atom}"
YOUTUBE = "https://www.youtube.com/feeds/videos.xml?channel_id="


def _date(text: str) -> datetime:
    try:
        value = parsedate_to_datetime(text)  # formato do RSS
    except ValueError:
        value = datetime.fromisoformat(text)  # formato do Atom
    return value if value.tzinfo else value.replace(tzinfo=SAO_PAULO)


def _clean(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())[:600]


def parse_feed(xml: bytes) -> list[dict]:
    root = ET.fromstring(xml)
    items = []
    for node in root.findall(".//item"):  # RSS
        items.append((node.findtext("title"), node.findtext("link"),
                      node.findtext("pubDate"), node.findtext("description")))
    for node in root.findall(f"{ATOM}entry"):  # Atom
        link = node.find(f"{ATOM}link")
        items.append((node.findtext(f"{ATOM}title"), link.get("href") if link is not None else None,
                      node.findtext(f"{ATOM}published"), ""))
    return [{"title": _clean(t), "url": u.strip(), "published": _date(d.strip()), "summary": _clean(s)}
            for t, u, d, s in items if t and u and d]


def fetch_feed(source: dict) -> list[dict]:
    url = source.get("url") or YOUTUBE + source["youtube_channel_id"]
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (morning-call-brief)"})
    with urlopen(request, timeout=30) as response:
        return parse_feed(response.read())
