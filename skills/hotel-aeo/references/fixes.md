# Writing the fixes

Draft into `AUDIT/fixes/`, one file per fix, named after the action (`01-dog-friendly-page.md`). Each file starts with: the action, the evidence it comes from (rows in the report), the prompts and locations it should move, who does it (hotel team, web vendor, booking engine vendor, GBP manager, revenue manager), and where it goes (URL, profile, or system).

Most hotel sites run on a website builder or a hotel CMS the hotel doesn't edit in code. Write fixes as **copy to paste**, **settings to change**, and **tickets for vendors**, not code, unless the site's code is in the working directory and the user asks for edits on a branch.

## Pages and copy

**A page for a traveller need where the hotel lost.** Title in the traveller's words ("Dog-friendly stays at The Marlow"). The first two sentences answer the question with facts (which rooms, fee, size limits, nearby walks). Then specifics: prices, rules, photos with alt text, a link to book with dates. One page per need: pets, families, accessibility, weddings and room blocks, car-free travel, parking, winter/off-season, the neighbourhood.

**Occasion pages.** Anniversary, honeymoon, wedding guests (with the venues and distances), girls' trip, remote work. Real packages if they exist; never invent one.

**Rooms page.** Every room type with size, beds, occupancy, view, accessibility features and a "from" price as text.

**FAQ / policies page.** Check-in/out, pets, parking and its price, fees, cancellation, children, accessibility, breakfast, restaurant hours. Written as questions travellers ask, with `FAQPage` structured data.

**Location page.** Walking and driving times to the station, airport, landmarks and venues, in text.

**Structured data.** A `Hotel` block with every property from `site-checks.md` and `sameAs` links to the hotel's profiles; `HotelRoom` blocks on room pages. Hand the web vendor the JSON-LD.

## Profiles (text to paste, hotel or GBP manager does it)

- Google Business Profile: description, category, every hotel attribute, outlet hours, answers to the top Q&A, photos named by room and amenity.
- Booking.com / Expedia extranet: description, facilities checklist, policies and fees, so they match `facts.md`.
- Tripadvisor, Apple Business Connect, Bing Places, Yelp: description and amenities matching the same one-line description.
- Affiliation and tourism-board listings.

## Vendor tickets

- **Web vendor**: robots.txt/CDN changes for AI search crawlers, server-rendered text for key pages, redirects for dead URLs, structured data, llms.txt, sitemap dates.
- **Booking engine vendor**: Google free booking links (on, working on every date, which rates are sent), deep-link support and its URL pattern, crawler access to non-rate pages, mobile usability problems found in the agent test, fee display, GA4 cross-domain tracking. Use the question list in `bookability.md` section 7.

Each ticket: the problem, the evidence (screenshots or the check output), the exact change, and how to verify it.

## Corrections and outreach (drafts only; never send)

- **Correction request** to a site with a wrong fact: what's wrong, the correct fact, the page that proves it. Under 100 words.
- **List inclusion request** to the editor of a "where to stay" list that names comp-set hotels: why the hotel fits the list's angle, one specific fact, a link. Under 100 words. Expect most to be ignored or to ask for payment; say so.
- **Press and creator pitches**: an angle tied to a gap in the answers (e.g. "nobody covers car-free stays from NYC").
- **Reddit or forum replies**: only where the hotel genuinely answers the question, with the affiliation stated plainly. Never pretend to be a guest, never use fake accounts or fake reviews, never offer incentives for reviews.

## Review checklist (every draft)

- Every fact matches `facts.md`; nothing invented (no fake awards, packages, quotes, reviews or statistics).
- The first two sentences answer the question.
- Prices, fees and policies are text, not images.
- Comp-set hotels are described fairly, or not at all.
- One page per need, not one page for everything.

## Shipping

Log each shipped fix with its date in `AUDIT/fixes/shipped.md`, so the rerun can compare before and after.
