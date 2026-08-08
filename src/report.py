"""Turns analysis + audit signals into the fix recommendations shown in the report:
LocalBusiness schema markup, an NAP consistency fix, and answer-first FAQ drafts.
"""
from __future__ import annotations

import json


def _schema_snippet(analysis: dict, url: str) -> str:
    payload = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": analysis["business_name"],
        "url": url,
        "telephone": analysis["phones_found"][0] if analysis["phones_found"] else "+1-XXX-XXX-XXXX",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": analysis["addresses_found"][0] if analysis["addresses_found"] else "Street address, City, Province",
        },
    }
    return json.dumps(payload, indent=2)


def _faq_draft(analysis: dict, category_questions: list[str]) -> list[dict]:
    business = analysis["business_name"]
    drafts = []
    for question in category_questions[:3]:
        drafts.append(
            {
                "question": question[0].upper() + question[1:] + "?",
                "answer": (
                    f"{business} — add a direct, specific answer here: current hours, "
                    f"what makes you the right pick, and a link to order or book."
                ),
            }
        )
    return drafts


def build_recommendations(analysis: dict, url: str, category_questions: list[str]) -> list[dict]:
    recommendations = []

    if not analysis["has_local_business_schema"]:
        recommendations.append(
            {
                "title": "Add LocalBusiness schema markup",
                "why": (
                    "No LocalBusiness structured data was found. AI engines rely on schema "
                    "to confirm what your business is, where it is, and how to contact it."
                ),
                "fix_type": "code",
                "fix": _schema_snippet(analysis, url),
            }
        )

    if not (analysis["phones_found"] and analysis["addresses_found"]):
        recommendations.append(
            {
                "title": "Publish consistent name, address, and phone (NAP)",
                "why": (
                    "A phone number and address were not both found on the crawled pages. "
                    "Missing or inconsistent NAP data makes it harder for AI engines to "
                    "confirm your business is real and current."
                ),
                "fix_type": "text",
                "fix": (
                    "Add your full business name, street address, and phone number to the "
                    "site footer or a Contact page, and make sure they match Google Business "
                    "Profile and Bing Places exactly."
                ),
            }
        )

    if not analysis["has_faq"]:
        recommendations.append(
            {
                "title": "Add answer-first FAQ content",
                "why": (
                    "No FAQ content was found. AI engines quote pages that directly answer "
                    "the questions customers actually ask, not general marketing copy."
                ),
                "fix_type": "faq",
                "fix": _faq_draft(analysis, category_questions),
            }
        )

    if not recommendations:
        recommendations.append(
            {
                "title": "Keep monitoring",
                "why": "Schema, NAP, and FAQ signals all look solid on the crawled pages.",
                "fix_type": "text",
                "fix": "Re-run this audit periodically to confirm AI engines keep recommending you as content changes.",
            }
        )

    return recommendations
