# Hotel AEO

An AI discoverability and bookability audit for independent and boutique hotels. When a traveller asks ChatGPT, Claude, Gemini, Perplexity, Google AI Mode or Copilot where to stay, it finds out whether the hotel is recommended, whether what AI says about it is true, whether the link sends the guest to the hotel's own site or to an OTA, and whether an AI agent can actually book it. Then it ranks what to fix.

Forked from [OpenAEO](https://github.com/wespreadjam/openaeo) by Jam (MIT). The measurement method comes from OpenAEO; everything hotel-specific, and the automated multi-engine collection, is new here.

## What the skill does

| Step | What happens |
|---|---|
| Intake | Property facts, comp set, OTAs and booking sites, the guest locations to ask from (feeder markets, in destination, international), the booking engine. A fact sheet the hotel confirms, used as the truth for every accuracy check. |
| Prompts | 60 to 120 discovery questions that never name the hotel (these drive every visibility score), in cohorts: destination, neighbourhood, occasion, traveller type, constraint, price, landmark, itinerary, "hotels like", agentic booking requests, in category words and traveller words. Plus 10 branded questions that do name it, kept separate and used only to check accuracy and booking links. |
| Collect | Automatic collection from Claude, ChatGPT, Perplexity and Gemini APIs, and from Google AI Mode, Google AI Overviews and Copilot via SerpApi, for every guest location, with repeated samples on high-priority prompts. Paste packs for the consumer apps (ChatGPT, Claude, Gemini, Perplexity, AI Mode, Copilot) to calibrate API numbers against what guests see. |
| Label | Claude labels each answer: the properties it recommends in order, the link it gives each, and every factual claim about the hotel. A hand-checked sample gives the agreement rate. |
| Score | Recommended rate, first place, share of voice against the comp set, **direct-link vs OTA-only rate**, consistency across samples, vacancy, and every split by engine, location, cohort, words and surface. |
| Accuracy | Every claim AI makes about the hotel checked against the fact sheet, traced to its source (Google Business Profile, OTA listings, old pages, press). |
| Sources | What AI cites for the destination, lists and threads that name the comp set but not the hotel, and the hotel's profiles across Google, Tripadvisor, OTAs, Apple, Bing and affiliations. |
| Site | AI crawler access on the site and booking engine, hotel structured data, rooms, rates and policies as text, booking engine vendor, iframes and deep links, sitemaps, and a crawl of key pages. |
| Bookability | A browser agent tries to reach a priced room for given dates, from the homepage and from AI answers' links. A Google Hotels check (via SerpApi) for the hotel and its comp set: is the hotel's own site a booking option on Google, at what price against OTAs, and which booking engine or connectivity partner feeds it. Deep links, rate parity, what can and can't be said about the booking engine, and booking inside the assistants. |
| Report | A one-page scorecard (discoverable, accurate, direct, bookable, Google direct, readable), the evidence, and a ranked fix list where every fix has an owner: hotel team, web vendor, booking engine vendor. |
| Fixes | Drafted page copy, structured data, profile text, vendor tickets, correction requests and outreach. Nothing is published or sent automatically. |
| Measure, rerun | AI referral tracking across site and booking engine, then the same prompts, engines, locations and samples rerun after fixes ship. |

Everything for one property lives in `audits/<property>/`. Add a folder per property to audit several.

### Install (Claude Code)

```
/plugin marketplace add noahmcgill/hotel-aeo
/plugin install hotel-aeo@hotel-aeo
```

Then ask: "run a hotel AEO audit for <hotel website>". Other agents: point them at `skills/hotel-aeo/SKILL.md`.

### Requirements

- Python 3. `site_check.py`, `score_answers.py`, `paste_pack.py` and `google_hotels.py` use only the standard library.
- `pip install anthropic` for the Claude engine and the labeller. Credentials: run `ant auth login` once (a browser sign-in to a Claude Console account, no key to copy), or set `ANTHROPIC_API_KEY`. The Console account is separate from a claude.ai subscription; API use is billed to it.
- API keys for the other engines you enable, as environment variables named in `engines.json`: `OPENAI_API_KEY`, `PERPLEXITY_API_KEY`, `GEMINI_API_KEY`, and `SERPAPI_API_KEY` (one key covers Google AI Mode, AI Overviews, Copilot and the Google Hotels check). Keys never go in the audit folder. An engine whose key is missing, rejected or out of credit is skipped (the rest still run) and listed in `engines-skipped.json`, so the report can say which engines are missing; add the key and rerun to fill them in.
- Meta AI and Grok have no suitable API; collect them by hand from the paste pack if the hotel's guests use them.
- Collection and labelling cost money. `collect.py --dry-run` and `label_answers.py --dry-run` count the calls first.

Provider APIs and model names change often. Check the models in `engines.json` before each audit, smoke-test with `collect.py AUDIT --limit 2`, and open the saved answers before a full run.

Tests (no network or API calls): `python3 -I skills/hotel-aeo/scripts/tests/test_scripts.py`.

## Knowledge base

| Folder | What's in it |
|---|---|
| [`knowledge/playbooks/`](knowledge/playbooks/README.md) | Start with the [hotel checklist](knowledge/playbooks/hotel-checklist.md). Also: fixing wrong facts, pages for traveller questions, getting onto the lists AI cites, picking pages to build first. |
| [`knowledge/method/`](knowledge/method/README.md) | OpenAEO's method: building question sets, collecting and scoring answers, avoiding false conclusions, tracking over time. |
| [`knowledge/case-studies/`](knowledge/case-studies/README.md) | OpenAEO's case studies from software and consumer brands, kept as evidence for the method. |

## License

MIT. Original work © openaeo contributors; hotel adaptation © Noah McGill.
