# Inputs: brand.json, facts.md, engines.json

Start from `templates/`. Fill what you can from the hotel's site, its Google Business Profile and its OTA listings; ask once for the rest. Write every assumption at the top of the report.

## brand.json

| Field | What to put | Why it matters |
|---|---|---|
| `brand`, `aliases` | the official name and every name guests and press use ("The Marlow", "Marlow Hudson") | name matching in answers |
| `domain` | the hotel's own site | own-site citations, direct links |
| `booking_engine.url`, `booking_hosts` | a real booking engine URL and every host the Book button can land on | links to these count as **direct**, not as third-party |
| `type`, `rooms`, `rate_range`, `description` | the one-line truth about the property | prompts, the labeller's context, profile consistency |
| `destination` | city, region, country, neighbourhood | prompts and location matching |
| `landmarks` | stations, airports, venues, attractions guests stay near | landmark prompts, distance facts |
| `guests` | 3 to 6 traveller types with a short blurb | prompt cohorts |
| `not_confused_with` | other properties with similar names, with their domain and words only they use | stops "Marlow" in Vermont counting as this hotel |
| `competitors` | the comp set: name → domain, or `{"domain", "aliases"}` | share of voice |
| `intermediaries` | extra domains → class (`ota`, `metasearch`, `review`, `maps`, `affiliation`, `social`, `press`, `tourism`) | link classification; defaults are built in |
| `locations` | where guests ask from (below) | collection and the location split |

### Comp set

4 to 8 hotels a guest would realistically pick instead: same area, similar price, similar style. A revenue manager's STR or rate-shopping comp set is the best starting point. Add, after the first scoring pass, any hotel the answers recommend in 2+ answers that you didn't list: AI's comp set is often not the hotel's.

Include one or two aspirational hotels (the property everyone names first in the destination) even if they're pricier: they show what "winning" looks like.

### Locations

Answers change with where the asker is. Use 3 to 5:

- the top 2 to 3 **feeder markets** (from booking data: guest postcodes or countries, or the GM's best guess),
- **in destination** (people already in town asking "where should we stay tonight", and the location Google surfaces use for "near me"),
- one **international** market if foreign guests matter (and consider asking that market's prompts in its language: see `prompts.md`).

Each location needs `id` (short, used in folder names), `label`, `city`, `region`, `country` (ISO 2-letter), `timezone` (IANA), `lat`, `lon`, and `serpapi_location` (SerpApi's location string; check it against SerpApi's locations list).

## facts.md

The truth answers are checked against. Draft it from the site, then have someone at the hotel confirm it, with a name and date at the top. Pay most attention to "things that changed recently": renamed outlets, closed restaurants, new pet or parking fees, renovations. Those produce most of the wrong answers.

## engines.json

Which engines to collect automatically, their models and the environment variables holding the keys. See `engines.md`. Never write a key into any file in the audit folder.
