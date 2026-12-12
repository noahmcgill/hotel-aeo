# Hotel checklist

The checks to run first for an independent or boutique hotel, grouped by what they protect, roughly in the order to fix them: free and fast first, slow last. Each has the check and where the skill covers it.

## 1. Facts AI repeats

- [ ] Google Business Profile attributes match reality: pets, parking (and its price), pool, accessibility, breakfast, check-in time. (`references/sources.md`)
- [ ] Booking.com and Expedia facility lists and policies match the hotel's fact sheet, especially fees and pet rules. (`references/accuracy.md`)
- [ ] Closed or renamed outlets, old packages and old room names are gone everywhere: site, GBP, OTAs, Tripadvisor. Old pages redirect.
- [ ] One description of the hotel, the same everywhere (type, neighbourhood, what it's known for).
- [ ] Name, address and phone identical across the site, GBP, Apple, Bing, OTAs and Tripadvisor.

## 2. Pages AI can read

- [ ] AI search crawlers allowed in robots.txt and not challenged by the CDN, on the site and on any booking-engine-hosted content pages. (`site_check.py`)
- [ ] Room types, beds, occupancy and a "from" price as text on the rooms page, not only in the booking widget.
- [ ] One FAQ/policies page answering pets, parking, fees, check-in/out, cancellation, children, accessibility, breakfast.
- [ ] A location page with walking and driving times to stations, airports, landmarks and the venues guests come for.
- [ ] Hotel structured data with address, geo, phone, check-in/out, pets, amenities, price range and `sameAs` to the hotel's profiles.
- [ ] Menus, rate cards and amenity lists as text, not only PDFs or images.

## 3. The path to a direct booking

- [ ] An AI agent can get from the homepage to a priced room for given dates. (`references/bookability.md`)
- [ ] The booking engine supports dated deep links, and the site's Book buttons use them.
- [ ] The booking engine is linked as well as embedded (not only inside an iframe).
- [ ] Google free booking links show the hotel's own site next to the OTAs, on every test date (`google_hotels.py`).
- [ ] Direct price at or below OTA prices for the same room and dates, with direct perks written as text.
- [ ] Cross-domain analytics between site and booking engine, so AI-referred bookings are counted. (`references/measure.md`)

## 4. Being recommended

- [ ] A page for each traveller need in the high-priority prompts where the hotel lost: occasions, traveller types, constraints.
- [ ] On the destination's most-cited "where to stay" lists, tourism board pages and Reddit threads, or a pitch sent to each. (`references/sources.md`)
- [ ] Recent reviews on Google and Tripadvisor that mention the things guests ask about (dogs, walkability, the rooftop).
- [ ] Affiliation and award pages (SLH, Tablet, Michelin Keys...) current and linked from the site.

## 5. Measure and rerun

- [ ] AI assistants channel in GA4, booking as a key event with revenue, "AI assistant" in "how did you hear about us".
- [ ] Same prompts, engines, locations and samples rerun 4 to 6 weeks after fixes ship.
