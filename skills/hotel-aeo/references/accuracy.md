# Accuracy: what AI gets wrong about the hotel

Hotels change faster than the web that describes them. A pool that's now seasonal, a restaurant that closed, a new pet fee, a renamed bar: AI repeats whatever its sources last said, and a wrong "no dogs allowed" loses the booking silently.

## Collect the claims

`label_answers.py` stores each answer's factual claims about the hotel in `labels.json` (`brand_claims`). Read them together with the branded answers. Group identical claims across engines and locations.

## Check each claim against facts.md

| Verdict | Meaning |
|---|---|
| correct | matches the fact sheet |
| wrong | contradicts the fact sheet |
| outdated | was true once (check "things that changed recently") |
| unconfirmed | the fact sheet doesn't say: ask the hotel, don't call it wrong |
| about another property | the answer mixed in a similar-named hotel |

Pay most attention to: fees (resort, parking, pet), pet and child policies, accessibility, seasonal amenities (pool, rooftop, restaurant days), check-in times, distances ("walkable to the station"), price level, and the hotel's type ("motel", "B&B", "chain").

## Trace each wrong claim to its source

1. If the answer cites URLs, open them: the wrong fact is usually there.
2. If not, look where engines learn hotel facts, in this order: Google Business Profile (attributes, description, Q&A, owner-answered questions), Booking.com and Expedia property pages (amenity checklists, "property policies"), Tripadvisor (amenities, old reviews mentioning the fact), the hotel's own old pages still live or cited (old PDFs, menus, seasonal pages), press and listicles, Wikipedia/Wikidata.
3. Search for the wrong phrasing in quotes plus the hotel's name.

Record for each: claim, truth, engines × locations that said it (counts), source URL or likely source, who can fix it (hotel via its extranet, its GBP manager, the web vendor, an editor), and the fix.

Save to `AUDIT/accuracy.md` as a table, worst first (wrong facts that block bookings, then ones that lower price or fit, then cosmetic).

Deeper method: `knowledge/playbooks/fixing-wrong-facts.md`.
