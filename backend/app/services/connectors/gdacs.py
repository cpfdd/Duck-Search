import html
from http.client import IncompleteRead
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.request import Request, urlopen

from app.schemas import RawSourceItem


GDACS_RSS_URL = "https://www.gdacs.org/xml/rss.xml"
NAMESPACES = {
    "dc": "http://purl.org/dc/elements/1.1/",
    "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
    "gdacs": "http://www.gdacs.org",
    "georss": "http://www.georss.org/georss",
}


def fetch_gdacs_raw_sources(
    limit: int = 10,
    query: str | None = None,
    crawled_at: str | None = None,
    timeout_seconds: int = 20,
) -> list[RawSourceItem]:
    request = Request(GDACS_RSS_URL, headers={"User-Agent": "geo-event-engine/0.1"})
    response = urlopen(request, timeout=timeout_seconds)
    try:
        try:
            raw_payload = response.read()
        except IncompleteRead as exc:
            raw_payload = exc.partial
        xml_text = raw_payload.decode("utf-8", errors="ignore")
    finally:
        response.close()
    return parse_gdacs_rss(xml_text, limit=limit, query=query, crawled_at=crawled_at)


def parse_gdacs_rss(
    xml_text: str,
    limit: int = 10,
    query: str | None = None,
    crawled_at: str | None = None,
) -> list[RawSourceItem]:
    root = parse_rss_root(xml_text)
    crawled_at_value = crawled_at or datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    query_lower = query.lower() if query else None
    raw_sources: list[RawSourceItem] = []

    for item in root.findall("./channel/item"):
        title = text_or_none(item.findtext("title"))
        description = clean_text(item.findtext("description"))
        haystack = " ".join(value for value in [title, description] if value).lower()
        if query_lower and query_lower not in haystack:
            continue

        guid = text_or_none(item.findtext("guid")) or stable_guid(title, description)
        if not guid:
            continue

        lat = float_or_none(item.findtext("geo:Point/geo:lat", namespaces=NAMESPACES))
        lon = float_or_none(item.findtext("geo:Point/geo:long", namespaces=NAMESPACES))
        gdacs_event_type = event_type_from_guid(guid)
        alert_level = alert_level_from_title(title)

        raw_sources.append(
            RawSourceItem(
                raw_id=f"raw_gdacs_{sanitize_id(guid)}",
                source_name="GDACS",
                source_type="rss",
                url=text_or_none(item.findtext("link")),
                title=title,
                body=description,
                language="en",
                published_at=parse_rfc_datetime(item.findtext("pubDate")),
                crawled_at=crawled_at_value,
                raw_metadata={
                    "connector": "gdacs_rss",
                    "gdacs_guid": guid,
                    "gdacs_event_type": gdacs_event_type,
                    "alert_level": alert_level,
                    "lat": lat,
                    "lon": lon,
                    "from_date": parse_rfc_datetime(item.findtext("gdacs:fromdate", namespaces=NAMESPACES)),
                    "to_date": parse_rfc_datetime(item.findtext("gdacs:todate", namespaces=NAMESPACES)),
                },
            )
        )
        if len(raw_sources) >= limit:
            break

    return raw_sources


def parse_rss_root(xml_text: str) -> ET.Element:
    try:
        return ET.fromstring(xml_text)
    except ET.ParseError:
        items = re.findall(r"<item\b.*?</item>", xml_text, flags=re.DOTALL)
        if not items:
            raise
        wrapped_xml = (
            '<rss version="2.0" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#" '
            'xmlns:gdacs="http://www.gdacs.org" '
            'xmlns:georss="http://www.georss.org/georss">'
            "<channel>"
            + "".join(items)
            + "</channel></rss>"
        )
        return ET.fromstring(wrapped_xml)


def parse_rfc_datetime(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def event_type_from_guid(value: str) -> str | None:
    match = re.match(r"([A-Za-z]+)", value)
    return match.group(1).upper() if match else None


def alert_level_from_title(value: str | None) -> str | None:
    if not value:
        return None
    match = re.match(r"(Green|Orange|Red)", value, flags=re.IGNORECASE)
    return match.group(1).lower() if match else None


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    without_tags = re.sub(r"<[^>]+>", " ", value)
    return text_or_none(html.unescape(without_tags))


def text_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def float_or_none(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def sanitize_id(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_").lower()


def stable_guid(*values: str | None) -> str | None:
    text = "_".join(value for value in values if value)
    return sanitize_id(text)[:80] if text else None
