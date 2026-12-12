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

## 3. Rates AI can see

- Are any rates on the hotel's site as text (a "from $X" on room pages)? If not, AI quotes OTA prices.
- Is the booking engine host reachable by AI crawlers (`site_check.py --booking-url`)? Many block bots entirely; that's normal for the rate calendar but bad for static room pages hosted there.
- Does Google show the hotel's own site in its hotel prices (free booking links)? Check on google.com for the hotel's name with dates.

## 4. Rate parity

For the 3 date pairs, record the direct price (with fees) and the price on Booking.com, Expedia and Google Hotels. Then compare with prices AI answers quoted (`brand_claims`). If OTAs are cheaper, AI will say so and send guests there. Record direct-booking perks and whether they're written as text where AI can read them.

## 5. Booking inside the assistants

For 5 high-priority prompts, in each assistant that offers in-chat hotel booking or OTA apps (check what's live in each at test time), record: does the hotel appear, at what price, and through which channel the booking would go. Date every observation; these surfaces change monthly.

## Output

`AUDIT/bookability.md`: the test table, the deep-link pattern, the parity table, the in-assistant observations, and a ranked list of blockers with who can fix each (web vendor, booking engine vendor, revenue manager).
