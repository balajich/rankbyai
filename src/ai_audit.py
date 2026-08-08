"""Simulates an AI visibility audit across four engines.

This proof of concept does not call live ChatGPT / Gemini / Claude /
Perplexity APIs -- that would require four paid API keys just to run a demo.
Instead it scores each engine deterministically from the same signals a real
audit would look at: whether the business has structured data, consistent
contact info, and answer-first content for an AI engine to quote from. The
scoring is seeded per domain + engine so results are stable across runs of
the same site, but still vary engine to engine (real engines don't agree with
each other either).

Swapping this module for one that calls real LLM APIs is the natural next
step; see README.md.
"""
from __future__ import annotations

import hashlib

ENGINES = ["ChatGPT", "Gemini", "Claude", "Perplexity"]

CATEGORY_QUESTIONS = {
    "pizza": [
        "best pizza near me open now",
        "good pizza place for delivery tonight",
        "where can I get a great slice nearby",
    ],
    "bakery": [
        "best bakery near me for a birthday cake",
        "fresh bread bakery nearby",
    ],
    "cafe": [
        "best cafe near me for a coffee meeting",
        "cozy coffee shop open now",
    ],
    "restaurant": [
        "good restaurant near me for dinner tonight",
        "best local restaurant for a date night",
    ],
    "hair_salon": [
        "good hair salon for a haircut nearby",
        "best salon for a blowout near me",
    ],
    "barbershop": [
        "good barbershop near me open now",
        "best barber for a fade nearby",
    ],
    "nail_salon": [
        "best nail salon near me for a manicure",
        "good nail salon open on weekends",
    ],
    "spa": [
        "best spa near me for a massage",
        "good spa for a relaxing day nearby",
    ],
    "fitness_studio": [
        "best fitness studio near me",
        "good yoga studio for beginners nearby",
    ],
    "general_local_business": [
        "best local business near me like this one",
        "good nearby option open now",
    ],
}

MENTION_THRESHOLD = 55


def _engine_seed(domain: str, engine: str) -> int:
    digest = hashlib.sha256(f"{domain}:{engine}".encode()).hexdigest()
    return int(digest[:8], 16)


def _base_score(analysis: dict) -> int:
    score = 10
    if analysis["has_local_business_schema"]:
        score += 30
    elif analysis["has_schema"]:
        score += 15

    if analysis["phones_found"] and analysis["addresses_found"]:
        score += 20
    elif analysis["phones_found"] or analysis["addresses_found"]:
        score += 10

    if analysis["has_faq"]:
        score += 20

    score += min(analysis["pages_crawled"], 5) * 3
    return min(score, 95)


def run_audit(domain: str, analysis: dict) -> dict:
    category = analysis["detected_category"]
    questions = CATEGORY_QUESTIONS.get(category, CATEGORY_QUESTIONS["general_local_business"])
    base = _base_score(analysis)
    business_name = analysis["business_name"]

    engine_results = []
    mentions = 0
    for engine in ENGINES:
        seed = _engine_seed(domain, engine)
        variance = (seed % 21) - 10  # deterministic -10..+10 per domain+engine
        score = max(5, min(98, base + variance))
        mentioned = score >= MENTION_THRESHOLD
        mentions += int(mentioned)
        question = questions[seed % len(questions)]

        if mentioned:
            summary = (
                f'{engine} mentions "{business_name}" when asked "{question}", '
                f"citing details found on the business's own site."
            )
            source = "business website"
        else:
            summary = f'{engine} does not mention "{business_name}" when asked "{question}".'
            source = "not found"

        engine_results.append(
            {
                "engine": engine,
                "visibility_score": score,
                "mentioned": mentioned,
                "sample_question": question,
                "summary": summary,
                "source": source,
            }
        )

    overall_score = round(sum(r["visibility_score"] for r in engine_results) / len(engine_results))

    return {
        "overall_score": overall_score,
        "engines_mentioning": mentions,
        "engines_total": len(ENGINES),
        "engine_results": engine_results,
        "simulated": True,
        "note": (
            "Simulated audit: this proof of concept scores visibility from on-site "
            "signals instead of calling live ChatGPT, Gemini, Claude, and Perplexity APIs."
        ),
    }
