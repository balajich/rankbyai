"""Extracts the on-site signals an AI engine would use to describe a business:
LocalBusiness schema markup, name/address/phone (NAP), and FAQ-style content.
"""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

PHONE_PATTERN = re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")
ADDRESS_HINT_PATTERN = re.compile(
    r"\d{1,5}\s+[A-Za-z0-9.\s]{3,40}\b(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|"
    r"Blvd|Drive|Dr|Way|Lane|Ln)\b",
    re.IGNORECASE,
)

LOCAL_BUSINESS_TYPE_HINTS = ("localbusiness", "restaurant", "business", "foodestablishment", "store")

BUSINESS_CATEGORY_KEYWORDS = {
    "pizza": ["pizza", "pizzeria"],
    "bakery": ["bakery", "cake shop", "pastry"],
    "cafe": ["cafe", "coffee shop", "coffee"],
    "restaurant": ["restaurant", "dining", "menu"],
    "hair_salon": ["hair salon", "haircut", "hairstylist"],
    "barbershop": ["barbershop", "barber shop", "barber"],
    "nail_salon": ["nail salon", "manicure", "pedicure"],
    "spa": ["day spa", "spa treatment", "massage therapy"],
    "fitness_studio": ["fitness studio", "yoga studio", "pilates", "boutique gym"],
}


def _detect_category(text: str) -> str | None:
    for category, keywords in BUSINESS_CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category
    return None


def analyze_pages(pages: list[dict]) -> dict:
    """Combine signals across all crawled pages into a single analysis dict."""
    schema_types: set[str] = set()
    schema_found = False
    phones: set[str] = set()
    addresses: set[str] = set()
    faq_found = False
    faq_questions: list[str] = []
    all_text: list[str] = []
    business_name: str | None = None

    for page in pages:
        soup = BeautifulSoup(page["html"], "html.parser")
        text = soup.get_text(" ", strip=True)
        all_text.append(text)

        if not business_name and soup.title and soup.title.string:
            business_name = soup.title.string.strip().split("|")[0].split(" - ")[0].strip()

        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "{}")
            except (json.JSONDecodeError, TypeError):
                continue
            records = data if isinstance(data, list) else [data]
            for record in records:
                if not isinstance(record, dict):
                    continue
                schema_found = True
                record_type = str(record.get("@type", "")).lower()
                schema_types.add(record_type)

                if record_type == "faqpage":
                    faq_found = True
                    entities = record.get("mainEntity", [])
                    if isinstance(entities, dict):
                        entities = [entities]
                    for entry in entities:
                        if isinstance(entry, dict) and entry.get("name"):
                            faq_questions.append(entry["name"])

                if not business_name and record.get("name"):
                    business_name = record["name"]
                if record.get("telephone"):
                    phones.add(str(record["telephone"]))

                address = record.get("address")
                if isinstance(address, dict):
                    parts = [address.get(k, "") for k in ("streetAddress", "addressLocality", "addressRegion")]
                    joined = ", ".join(p for p in parts if p)
                    if joined:
                        addresses.add(joined)
                elif isinstance(address, str) and address:
                    addresses.add(address)

        for match in PHONE_PATTERN.finditer(text):
            candidate = match.group(0).strip()
            if len(re.sub(r"\D", "", candidate)) >= 10:
                phones.add(candidate)

        for match in ADDRESS_HINT_PATTERN.finditer(text):
            addresses.add(match.group(0).strip())

        if soup.find(["h1", "h2", "h3"], string=re.compile("faq|frequently asked", re.IGNORECASE)):
            faq_found = True

    joined_text = " ".join(all_text).lower()
    detected_category = _detect_category(joined_text)

    has_local_business_schema = any(
        any(hint in schema_type for hint in LOCAL_BUSINESS_TYPE_HINTS) for schema_type in schema_types
    )

    return {
        "pages_crawled": len(pages),
        "business_name": business_name or "Unknown business",
        "detected_category": detected_category or "general_local_business",
        "has_schema": schema_found,
        "has_local_business_schema": has_local_business_schema,
        "schema_types_found": sorted(schema_types),
        "phones_found": sorted(phones)[:3],
        "addresses_found": sorted(addresses)[:3],
        "has_faq": faq_found,
        "faq_questions_found": faq_questions[:5],
    }
