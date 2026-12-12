# Site checks

`scripts/site_check.py <domain> --booking-url <url>` does the checks marked (script). Then do the manual ones.

## Can AI reach the site and the booking engine?

- **robots.txt (script)**, on the hotel's site and on the booking engine host, for: OAI-SearchBot and ChatGPT-User (ChatGPT search and browsing), GPTBot (OpenAI training), PerplexityBot and Perplexity-User, Claude-SearchBot, Claude-User and ClaudeBot, Googlebot, Google-Extended, Bingbot, DuckAssistBot, MistralAI-User, Meta-ExternalAgent, Amazonbot, Applebot-Extended. Paths checked: `/`, rooms, offers, dining, the booking path. Blocking a training bot is a choice; blocking a search or user bot means that engine can't read those pages when answering. Google-Extended also controls Gemini grounding.
- **CDN or firewall (script)**: homepage fetched as a browser and as each AI crawler. A 403, 429 or challenge for crawlers only points at the CDN's bot settings. Caveat: the script fakes user agents from your IP; real crawlers come from published IP ranges, so confirm in the CDN or firewall logs before changing anything.
- **JavaScript (script)**: readable text in the raw HTML. Many hotel website builders render with JavaScript; most AI crawlers don't run it and see an empty page.
- **Booking engine (script)**: the vendor (detected from links and scripts), whether booking happens on a separate host, inside an iframe, or in a JavaScript widget, whether the booking URL accepts dates in the URL (a deep link AI and guests can use), and whether the booking host answers crawlers.

## Can AI understand it?

- **Hotel structured data (script)**: JSON-LD types on the homepage and room pages: `Hotel` / `LodgingBusiness` (or `BedAndBreakfast`, `Resort`), `HotelRoom` / `Suite`, `Offer`, `Restaurant`, `FAQPage` only where the page really is Q&A. Properties checked on the lodging entity: `name`, `address`, `geo`, `telephone`, `url`, `image`, `priceRange`, `checkinTime`, `checkoutTime`, `petsAllowed`, `amenityFeature`, `numberOfRooms`, `starRating`, `aggregateRating`, `sameAs` (should link GBP/Maps, Tripadvisor, Instagram and affiliations).
- **Rooms, rates and fees as text (script)**: on the rooms/accommodations page, whether room names, "from" prices and fees appear in the raw HTML. Rates inside the booking widget can't be quoted, so AI quotes the OTA's price instead.
- **Policies as text (script)**: whether pets, parking, check-in and cancellation are written on the site at all (homepage, FAQ or policies page).
- **Name, address, phone (script)**: the NAP in the raw HTML, to compare with Google Business Profile and OTAs.
- **Canonical, llms.txt, sitemap (script)**: canonical on key pages, `/llms.txt` present and current, sitemap with real last-modified dates.

## Crawl of key pages (script, `--crawl N`)

Up to N sitemap pages, rooms/suites/offers/packages/dining/spa/weddings/events/meetings/location/neighbourhood/FAQ/policies/accessibility first, legal and careers last. Each checked for a non-200 status, `noindex`, a missing or foreign canonical, and almost no raw-HTML text.

## Manual checks

- **Dead pages AI still cites**: every own URL in `results.json` → `curl -sI`. Redirect 404s (old room names, closed outlets, past packages) to the closest live page.
- **Server logs**: count AI crawler hits by page if the host allows log export (see `measure.md`). Pages crawlers never fetch can't be cited.
- **Search Console and Bing Webmaster Tools**: key pages indexed; sitemap submitted; IndexNow for Bing.
- **Multilingual pages**: if international guests matter, translated pages with `hreflang`; or at least a clear English page they'd find.
- **Image-only content**: menus, rate cards, and amenity lists as PDFs or images can't be quoted reliably. Put the text on the page.
- **Accessibility page**: a specific page listing accessible room features. AI is asked about accessibility often and usually has nothing to quote.
