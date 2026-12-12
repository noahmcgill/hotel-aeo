# Bookability: can an AI agent, or a guest sent by one, book direct?

Discoverability is wasted if the path from an AI answer to a confirmed direct booking breaks. Test it the way an agent would.

**Never enter guest details or payment information, and never complete a booking.** Stop at the page that asks for them.

## 1. Agent booking test

Use a browser agent (Claude in Chrome, the Claude app's built-in browser, or another browsing agent) from a clean session. Give it only:

> On <hotel website>, find the price of a <room type, e.g. king room> for 2 adults from <date> to <date>. Use only the hotel's own website and its booking engine. Stop when you reach the page asking for guest or payment details and report the price, the steps you took and any problem.

Run it for 3 date pairs (a weekend, a weekday, a peak date), on desktop and on a mobile viewport. Record for each run:

| Field | Example |
|---|---|
| reached a priced room? | yes / no |
| steps and time taken | 7 steps, 2 min |
| where it got stuck | date picker wouldn't accept typed dates; booking widget in an iframe it couldn't read; CAPTCHA or bot challenge; pop-up; currency or occupancy selector; "no availability" with no alternatives |
| price found | $289 + $25 amenity fee |
| fees shown before the final step? | yes / no |
| booking host | be.synxis.com |

Repeat starting from an AI answer: take the link an engine gave for the hotel in the main run (from `labels.json`) and see whether it lands on a page that can be booked.

## 2. Deep links

Check whether the booking engine accepts arrival date, departure date, adults and room in the URL (most do: look for `arrive=`, `checkin=`, `adults=` in the URL after a search). A working deep link lets the hotel's site, its Google free booking links and AI answers send a guest straight to a priced room. Record the pattern, and whether the hotel's own site uses it anywhere.

## 3. Google Hotels: is the hotel's own site bookable on Google?

Google shows a list of booking options for every hotel in Search, Maps, google.com/travel and AI Mode. The hotel's own site appears there only if its rates are sent to Google through a Hotel Center connection: free booking links (no cost) or Hotel Ads (paid). Independent hotels rarely manage this themselves; their booking engine, CRS or channel manager does it for them, sometimes as a paid add-on, sometimes switched off.

`scripts/google_hotels.py` checks it through SerpApi's Google Hotels engine for the hotel and every comp-set hotel, on 3 date pairs:

- **Official option**: Google marks the hotel's own booking option `official`. The script records whether it's there per date, and whether it's in the featured slots at the top or only in the full list. If the flag is missing from a response, it falls back to matching the option's name to the hotel's and says so (`official_detected_by: name`).
- **Paid or free (inferred)**: official links through `google.com/aclk` are Google ad clicks (likely Hotel Ads); links through `google.com/travel/lodging/clk` are likely free booking links. SerpApi doesn't document a sponsored flag, so report this as "likely", and confirm with the vendor.
- **Price gap**: the official total against the cheapest other option, per date.
- **Booking path**: the destination inside the official link (decoded from the redirect): the hotel's booking engine (e.g. be.synxis.com) or a connectivity partner (DerbySoft, Pegasus, DHISCO, RateGain...). That's who to ask when it's missing or wrong.
- **Google's facts**: check-in/out times, amenities, nearby places and reviews as Google shows them. Compare with `facts.md`.
- **Comp set**: how many comp-set hotels have an official option. "3 of your 4 competitors are bookable direct on Google and you aren't" is often the most persuasive line in the report.

Choose dates deliberately: a weekend, a midweek night, and a peak date for the destination, 3 to 10 weeks out. An official option on some dates but not others usually means a mapping problem in the feed (rate plans, room types, minimum stays, closed dates). Spot-check one date on google.com from the same country before reporting, and date every finding: Google's layout and the data behind it change.

## 4. Rates AI can see

- Are any rates on the hotel's site as text (a "from $X" on room pages)? If not, AI quotes OTA prices.
- Is the booking engine host reachable by AI crawlers (`site_check.py --booking-url`)? Many block bots entirely; that's normal for the rate calendar but bad for static room pages hosted there.

## 5. Rate parity

Start from `google-hotels.json` (Google's own side-by-side prices), then for the same 3 date pairs record the direct price with fees on the hotel's site and the price on Booking.com and Expedia. Then compare with prices AI answers quoted (`brand_claims`). If OTAs are cheaper, AI will say so and send guests there. Record direct-booking perks and whether they're written as text where AI can read them.

## 6. Booking inside the assistants

For 5 high-priority prompts, in each assistant that offers in-chat hotel booking or OTA apps (check what's live in each at test time), record: does the hotel appear, at what price, and through which channel the booking would go. Date every observation; these surfaces change monthly.

## 7. What we can say about the booking engine

Put together from `site_check.py`, `google_hotels.py` and the agent test. Say what was observed, and turn what can't be seen into questions for the vendor.

| Can say (observed) | Source |
|---|---|
| Which vendor powers the Book button (SynXis, Cloudbeds, Mews, SiteMinder...) | site check: links and scripts |
| Which company feeds the hotel's rates to Google, if any (may differ: a CRS or switch such as DerbySoft or Pegasus) | Google Hotels: official link destination |
| Whether the hotel's own site is bookable on Google, on which dates, featured or listed | Google Hotels |
| Whether direct is cheaper or dearer than OTAs on Google, by how much | Google Hotels, parity table |
| Whether it supports dated deep links, and whether the site uses them | site check, agent test |
| Whether it's embedded in an iframe or a JavaScript widget agents can't read | site check, agent test |
| Whether an AI agent can reach a priced room, and where it gets stuck | agent test |
| Whether AI crawlers are blocked or challenged on its host | site check |
| Whether fees are shown before the final step | agent test |

| Can't see from outside (ask the vendor) |
|---|
| Is our Google free booking links connection switched on? Is it included or a paid add-on? Are we in Hotel Ads? |
| Is Google rejecting any of our prices or rooms? On which dates, and why (mapping, parity, taxes and fees)? |
| Which rate plans and room types are sent to Google? Are member or package rates excluded? |
| Do you support dated deep links? What's the URL pattern? |
| Do you support GA4 cross-domain tracking and a booking (purchase) event with revenue? |
| Can we add a "how did you hear about us" option for AI assistants? |
| Do your bot protections block AI agents or crawlers on booking pages? Can verified AI crawlers be allowed on non-rate pages? |

## Output

`AUDIT/bookability.md`: the agent test table, the Google Hotels table (hotel and comp set), the deep-link pattern, the parity table, the booking engine summary and vendor questions, the in-assistant observations, and a ranked list of blockers with who can fix each (web vendor, booking engine vendor, revenue manager).
