# Why the comp set wins: sources and profiles

## 1. What AI cites for this destination

From `results.json` (`top_cited_domains`, `channel_counts`), list:

- the 15 most-cited domains across discovery answers, with their class (`ota`, `press`, `social`...),
- per engine (each engine leans on different sources: Perplexity cites heavily, Gemini often cites little),
- per location (local press and tourism boards can dominate "in destination" answers).

Save every cited URL with the answers that cite it.

## 2. Pages that name comp-set hotels and not this one

For the 10 most-cited third-party pages (lists, articles, Reddit threads, YouTube videos, tourism board pages), note which hotels each names, where this hotel is or that it's missing, and any wrong fact about it. Then search for more, even uncited: `best hotels in <destination>`, `where to stay in <destination>`, `<destination> boutique hotel`, `<top comp-set hotel>` + `review`, `site:reddit.com <destination> hotel`, `site:youtube.com <destination> where to stay`. List pages naming 2+ comp-set hotels but not this one, with the author or editor and a contact or "suggest an update" route. That's the outreach list.

## 3. Profiles across the sites AI leans on

Check each, and put them side by side:

| Site | What to check |
|---|---|
| Google Business Profile | category (Hotel / Boutique hotel), description, hotel attributes (pets, parking, pool, accessibility), photos, hours of outlets, Q&A, review count and recency, owner responses, "book" links and free booking links |
| Google Hotel Center / free booking links | whether the hotel's own site appears as a booking option next to OTAs, and at what price (`google_hotels.py`; see `bookability.md` section 3) |
| Tripadvisor | ranking in the destination, description, amenities, awards, review recency |
| Booking.com, Expedia (and Hotels.com, Agoda) | property description, facilities checklist, policies (pets, parking fees, check-in), review score and count |
| Apple Business Connect / Apple Maps | listing exists, name, category, photos |
| Bing Places | listing exists and matches (Copilot answers from Bing) |
| Yelp | for restaurant-led hotels especially |
| Affiliations | SLH, Design Hotels, Relais & Châteaux, Historic Hotels, Tablet, Mr & Mrs Smith, Michelin Keys, Forbes: membership pages and descriptions |
| Wikipedia / Wikidata | for historic buildings: an entry, correct name and coordinates |
| Tourism board (DMO) | listed in "where to stay", correct description |
| Instagram / TikTok / YouTube | presence and recent coverage by travel creators |

For each: the one-line description today, what's wrong or missing, review count and most recent review date, and the fix. Inconsistent names, categories or addresses across these sites make engines blur the hotel with another or describe it vaguely.

## 4. Why their pages beat this hotel's

For each high-priority prompt where a comp-set hotel was recommended and this one wasn't, open the comp-set hotel's page the answer cited (if any) and this hotel's nearest equivalent. Compare: does the page answer the traveller's question in the first lines (dogs allowed? walk to the station?), are prices, fees and policies written as text, is there a page for that occasion or need at all, is the content current. One line per prompt.

## 5. What ranks on Google for the same questions

Google AI Mode and AI Overviews start from Google's results. For the 15 most commercial prompts, note the top organic results and whether this hotel's site, its GBP or its OTA pages appear. Your search tool isn't Google: say so, and have the user check a few on google.com from the main feeder market.

Save to `AUDIT/sources.md`.
