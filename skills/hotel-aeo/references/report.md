# The report

`AUDIT/report.md`, in this order. Plain words, short tables, every number with its denominator, engine and location. Write for a general manager first and keep the evidence below for whoever does the work.

## 1. Scorecard (one page)

| Area | Grade | The one number | Biggest issue |
|---|---|---|---|
| Discoverable | A–F | recommended in N of M discovery answers (and first in N) | e.g. absent from every "dog friendly" answer |
| Accurate | A–F | N wrong facts, repeated in N answers | e.g. 4 engines say there's no parking |
| Direct | A–F | direct link in N of M answers that recommend the hotel | e.g. 70% of links go to Booking.com |
| Bookable | A–F | agent reached a priced room in N of 6 tries | e.g. date picker blocks agents |
| Google direct | A–F | own site bookable on Google on N of 3 dates; N of M comp-set hotels are | e.g. no free booking links; competitors have them |
| Readable | A–F | site checks passed N of M | e.g. Cloudflare challenges ChatGPT's crawler |

Then 3 sentences: the most important true finding, the biggest opportunity (often the vacancy: questions nobody wins), and the first three fixes. Grades are a summary of the numbers, so define them in the report (e.g. Discoverable A = recommended in over 40% of answers and first in over 15%) and keep the same definitions on reruns.

## 2. What was measured

Hotel, comp set, locations, engines and models, surfaces (API vs app), prompts per cohort, samples, dates, label-audit agreement. Engines and checks that were skipped and why (`engines-skipped.json`, a `skipped` entry in `google-hotels.json`): their numbers are missing, not zero, so leave their rows out of tables rather than showing 0%. Assumptions to correct.

## 3. Discoverability

- Scoreboard: recommended, first place, mention, citation, share of voice vs each comp-set hotel.
- By location, by engine, by cohort, category vs traveller words.
- Consistency across samples for high-priority prompts.
- App vs API on the shared prompts.
- Why you lost: count per label, with one example each.
- Who wins instead: each property recommended ahead of this hotel in 2+ answers, and new names not in the comp set.
- Open ground: prompts where nobody is recommended.

## 4. Accuracy

The wrong-facts table from `accuracy.md`, worst first, with sources.

## 5. Direct vs OTA

Link channel shares for this hotel vs the comp set, by engine. Which OTAs AI sends guests to. Rate parity findings. In-assistant booking observations.

## 6. Bookability

The agent test table, the Google Hotels table for the hotel and comp set, deep links, the booking engine summary (what was observed, and the questions for the vendor), blockers and owners.

## 7. Sources and profiles

Most-cited sources, pages naming the comp set but not this hotel, the profile comparison table.

## 8. Site

Problems from `site-check.json` and the manual checks, worst first.

## 9. Fix list

10 to 20 actions, ranked by how many high-priority answers each could move, weighted toward booking-close cohorts, with quick and free fixes (profiles, facts) above slow ones (press). Every action: what, owner, effort (hours/days/weeks), evidence row, prompts and locations it targets. Specific, e.g.:

- "Change Google Business Profile attribute 'Pets allowed' to Yes; 4 engines say pets aren't allowed in 23 answers."
- "Ask the web vendor to allow OAI-SearchBot through Cloudflare; ChatGPT's crawler gets a challenge page."
- "Write a 'Car-free from NYC' page; 18 of 30 car-free answers recommend no hotel at all."
- "Ask SynXis to switch on Google free booking links; the hotel's own site isn't a booking option on Google on any of 3 dates, while 3 of 4 comp-set hotels' are."
- "Add `arrive`/`depart` deep links to every room page's Book button; agents failed at the date picker in 4 of 6 runs."

Never vague ("improve content", "build authority").

## 10. Measurement

What's tracked and the baselines (from `measure.md`).

## 11. Limits

Engines, surfaces and locations measured and not measured, samples, dates, the API vs app caveat, label agreement, anything that failed to collect.
