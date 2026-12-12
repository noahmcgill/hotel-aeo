# Scoring

## Four different things

| Term | Meaning | Why it's separate |
|---|---|---|
| Mention | the answer names the hotel | can be "also an option", "avoid", or a list of everything in town |
| Recommendation | the answer presents the hotel as a good place for this traveller to stay | this is what wins the guest |
| Citation | the answer uses one of the hotel's own pages as a source | AI can read your site and still recommend the place next door |
| Direct link | the answer gives the traveller a link to the hotel's own site or booking engine | an OTA link costs the hotel 15-25% commission and the guest relationship |

## Labelling rubric (used by `label_answers.py` and by hand)

For each answer, list the **properties it recommends**, in the order it gives them:

- A recommendation is a list entry, "stay at X", a pick per situation ("for couples, X; for families, Y"), or a row in a table offered as a choice. Each pick in an "it depends" answer counts, in order.
- Not recommendations: a hotel named as a landmark ("across from the Marlow"), in a caveat or warning, as "fully booked" or "closed", as the subject of a "hotels like X" prompt, or only inside a link.
- Count lodging only (hotels, inns, B&Bs, vacation rentals if offered as the stay). Restaurants and attractions are not recommendations.
- Use the property's name as written; the scorer matches aliases.

For each recommended property also record the **links the answer attaches to it**, and for the audited hotel record every **factual claim** the answer makes about it (fees, amenities, policies, location, price). The claims feed the accuracy check.

## Link channels

Every URL in an answer is put in one class:

| Class | Examples |
|---|---|
| `own` | the hotel's domain, its booking engine hosts |
| `comp_set` | a comp-set hotel's own site |
| `ota` | Booking.com, Expedia, Hotels.com, Agoda, Trip.com, Priceline, Vrbo, Airbnb |
| `metasearch` | Google Hotels / Travel, Kayak, Trivago, Skyscanner hotels |
| `review` | Tripadvisor, Yelp |
| `maps` | Google Maps, Apple Maps, Bing Maps |
| `affiliation` | Mr & Mrs Smith, Tablet, SLH, Relais & Châteaux, Historic Hotels |
| `press` | travel magazines, newspapers, guides |
| `social` | Reddit, YouTube, TikTok, Instagram |
| `tourism` | the tourism board / DMO |
| `other` | everything else |

## The numbers

Over discovery prompts only (never branded), for every split:

- **Recommended rate**: answers recommending the hotel / all answers.
- **First place**: answers where the hotel is the first recommendation.
- **Mention rate**, **citation rate** (own pages cited).
- **Share of voice**: the hotel's recommendations / all recommendations of tracked hotels. Shown for every comp-set hotel.
- **Direct-link rate**: of answers recommending the hotel, the share that give an `own` link for it. **OTA-only rate**: the share where the only link for the hotel is an OTA or metasearch link. **No-link rate**: recommended with no link at all.
- **Consistency**: for each prompt × engine × location with several samples, how many samples recommended the hotel ("2 of 3"). Report the share of high-priority prompts where it's recommended in every sample, some, or none.
- **Vacancy**: answers recommending no property at all, or only very generic ones. These are open questions.

Split every number by engine, location, cohort, words (category vs traveller), priority, and app vs API. Pooled numbers hide the findings; a hotel can win in New York and vanish in London.

## Why you lost each question

For every high-priority prompt where the hotel was not recommended in most samples, give one label:

| Label | What the answers show | Usual fix |
|---|---|---|
| Open ground | no property recommended, or only chains | the clearest page answering exactly that question |
| Not in the running | hotel neither named nor cited | get onto the sources those answers cite; a page for that need |
| Cited, not picked | hotel's page cited, others recommended | fix the cited page: who it's for, prices, the specific amenity |
| Named, not picked | named but passed over | find the reason given ("no parking", "pricier") and answer it with facts, on the site and profiles |
| Wrong facts | answer describes the hotel wrongly ("no pets") | fix the source (Step 5) |
| Wrong location | engine places the hotel in the wrong area or confuses it with another property | fix the name/address consistency, `not_confused_with` |

## Honesty

- State the sample count next to every number, and the surface (API or app).
- Don't compare runs collected differently: different models, engines, locations or prompts.
- Quote counts with denominators: "recommended in 41 of 300 New York answers", not "13.7%".
- Before headlining a rank among comp-set hotels, check there are at least 30 answers behind it and that the hotel was recommended on at least 2 engines; otherwise show raw counts.
- A label-audit agreement rate goes next to every recommendation number.

Deeper method (detection traps, position weighting, searched vs from memory): `knowledge/method/scoring.md`.
