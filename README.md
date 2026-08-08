# RankByAI

A proof of concept for auditing how visible a local business is to AI search
engines (ChatGPT, Gemini, Claude, Perplexity), and showing the specific fixes
that close the gap: LocalBusiness schema markup, consistent name/address/phone
(NAP), and answer-first FAQ content.

Enter a website, click Analyze, and RankByAI crawls the site, checks it for
the signals AI engines rely on, and reports back a visibility score per
engine plus concrete fixes.

## Why this exists

Local businesses have spent years optimizing for Google. That doesn't
transfer to AI assistants, which pull from different sources (Bing data for
ChatGPT, Google Business Profile for Gemini, cited web pages for Perplexity)
and mostly can't find or recommend a business that hasn't structured its site
for them. This proof of concept demonstrates the core audit-and-fix loop
described in the RankByAI project proposal.

**Important limitation:** this proof of concept does not call live ChatGPT,
Gemini, Claude, or Perplexity APIs — that would require four separate paid
API keys just to run a demo. Instead, `src/ai_audit.py` simulates each
engine's response deterministically from the same on-site signals a real
audit would look at (schema markup, NAP, FAQ content). The score is stable
for a given site but varies engine to engine, the way real engines disagree.
Swapping in real API calls is the natural next step — see "Next steps" below.

## Running it locally

Requires Python 3.10+.

```bash
cd rankbyai
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:8014**.

The frontend is plain React loaded from a CDN via the browser's native
`<script>` tags, so no npm install or build step is needed — `pip install`
is the only setup required.

Try the built-in sample: click "Try the sample: https://hometownpizza.ca/"
on the homepage, or type any other website URL and click Analyze.

If a URL can't be reached (no internet access, site down, etc.), RankByAI
falls back to a cached sample dataset for `hometownpizza.ca` so the demo
still works; any other unreachable URL returns a clear error instead of
crashing.

## Project structure

```
rankbyai/
├── app.py                       # FastAPI entry point (routes, port 8014)
├── requirements.txt
├── .gitignore
├── README.md
├── data/
│   ├── sample_hometownpizza.json  # bundled fallback data for the sample URL
│   └── audits.json                # audit history, created at runtime (gitignored)
├── src/
│   ├── crawler.py                # same-domain breadth-first crawl (requests + BeautifulSoup)
│   ├── analyzer.py               # extracts schema.org markup, NAP, FAQ signals from pages
│   ├── ai_audit.py               # simulated per-engine visibility scoring
│   ├── report.py                 # turns signals into fix recommendations
│   └── store.py                  # JSON-file persistence for audit history
├── templates/
│   └── index.html                # page shell that loads React from a CDN
└── static/
    ├── app.js                    # React app (no build step, no JSX)
    └── styles.css
```

## Implemented features

- **Website crawl** — breadth-first crawl of same-domain pages starting from
  the homepage, capped at 8 pages so an audit stays fast.
- **Signal extraction** — detects `application/ld+json` schema (and whether
  it's a LocalBusiness-type record), phone numbers, street addresses, and
  FAQ content/markup across the crawled pages.
- **Business category detection** — simple keyword matching (pizza, bakery,
  cafe, salon, spa, fitness studio, etc.) used to pick realistic sample
  customer questions for the audit, matching the pattern in the project
  proposal ("best pizza near me open now").
- **Simulated 4-engine audit** — ChatGPT, Gemini, Claude, and Perplexity each
  get a deterministic visibility score and a mention/no-mention verdict.
- **Fix recommendations** — a ready-to-use LocalBusiness JSON-LD snippet, an
  NAP consistency fix, and draft answer-first FAQ content, generated from
  what's actually missing on the site.
- **Monitoring dashboard** — every audit run is saved to `data/audits.json`;
  the homepage lists audit history with a "Re-run" button per entry so an
  owner can track whether visibility is trending up over time.
- **Graceful fallback** — if a site can't be crawled, RankByAI uses a bundled
  sample dataset for `hometownpizza.ca` so the proof of concept always has a
  working demo path, and returns a clear error for any other unreachable URL.

## Next steps (beyond this proof of concept)

- Replace `src/ai_audit.py`'s simulated scoring with real calls to the
  ChatGPT, Gemini, Claude, and Perplexity APIs.
- Move audit history from a JSON file to a real database.
- Add scheduled (cron-based) re-audits instead of manual "Re-run".
- Add multi-location support and an agency/white-label view.
