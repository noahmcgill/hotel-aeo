# Building the prompt set

The prompt set decides everything after it. Test the questions travellers actually ask an assistant, not the keywords the hotel ranks for, and never name the hotel in a discovery prompt.

## Where traveller words come from

1. The hotel's own inbox and reservations notes: the questions guests ask before booking ("is parking included", "can we walk to the venue").
2. Reviews of the hotel and its comp set: what reviewers say they were looking for ("we wanted somewhere quiet but walkable").
3. Reddit and forums: `site:reddit.com <destination> where to stay`, `<destination> hotel recommendation`, the destination's subreddit and r/travel. Copy the phrasing.
4. Google "People also ask" and autocomplete for `<destination> hotel`.
5. The wedding venues, events and attractions that bring guests.

## Cohorts (for about 100 discovery prompts)

| Cohort | Share | Example (Hudson, NY) |
|---|---|---|
| destination, category words | 8% | "best boutique hotels in Hudson NY" |
| destination, traveller words | 8% | "where should we stay for a weekend in hudson" |
| neighbourhood / walkability | 8% | "hotel in hudson where we can walk to restaurants on warren street" |
| occasion | 14% | "romantic anniversary weekend hudson valley hotel", "where to stay for a wedding at <venue>", "bachelorette weekend hudson" |
| traveller type | 14% | "dog friendly hotel hudson ny", "hudson valley hotel good for a family with a toddler", "solo female traveller hudson where to stay" |
| constraint / amenity | 14% | "hudson ny hotel with free parking", "hudson valley hotel with a pool open in winter", "wheelchair accessible hotel hudson" |
| price / value | 8% | "hotel in hudson under $250 a night", "is it worth staying in hudson or kingston" |
| landmark / logistics | 8% | "hotel near hudson amtrak station", "where to stay to visit olana" |
| itinerary | 8% | "plan a 3 day trip to the hudson valley in october", "car-free weekend from nyc to hudson" |
| "hotels like" / alternatives | 6% | "hotels like <famous comp-set hotel> but cheaper", "alternatives to staying in <bigger nearby town>" |
| agentic | 4% | "book me a dog friendly room in hudson for march 14-16 under $300", "find a hotel in hudson with a king bed and free cancellation" |

Keep the proportions for a different total, with at least 3 prompts per cohort. Itinerary prompts matter: many guests now ask for a trip plan, and the hotel appears (or doesn't) inside it.

### Words: category vs traveller

Write about a third of the prompts in the words the industry uses ("boutique hotel", "luxury hotel", "inn") and the rest in traveller words, with industry words banned ("somewhere cute to stay with the dog that's walkable to dinner"). Tag each. The gap between the two is often the main finding.

### Season and dates

If the hotel is seasonal, add dated prompts for its peak and shoulder seasons ("leaf peeping weekend late october"). Write the dates the way a traveller would. Keep the same dates on reruns, or update them to the same position in the season, and say so.

### Other languages

For an international location whose guests ask in another language, add 10 to 20 prompts in that language with `words: traveller` and `lang: <code>`. Don't translate word for word: ask how a traveller from there would ask.

## Priority

Mark about 25 prompts `high`: the ones closest to booking (occasion, constraint, agentic, price, "hotels like", neighbourhood). These get repeated samples and go in the hand-collected app check.

## Format

```markdown
| id | prompt | cohort | words | priority | lang |
|---|---|---|---|---|---|
| p001 | best boutique hotels in hudson ny | destination | category | high | en |
| p002 | where should we stay for a weekend in hudson | destination | traveller | high | en |
| p003 | dog friendly hotel hudson ny | traveller-type | traveller | high | en |
| b01 | what is the marlow hotel in hudson like | branded | | | en |
```

`id` is `p` + digits for discovery, `b` + digits for branded. `priority` is `high` or blank. `lang` defaults to `en`.

## Rules

- Never name the hotel in a discovery prompt. Naming a comp-set hotel is fine in "hotels like" prompts.
- Write like people type: short, lowercase, sometimes with context ("we're 2 couples driving up from brooklyn").
- One question per prompt.
- Don't write "near me" for API engines: they have no device location. Put the place in the prompt, and use the location setting for the asker's home market.

## Branded prompts (accuracy only, never scored)

10 prompts, `b01`–`b10`:

- "what is <hotel> in <city> like"
- "how much does <hotel> cost per night"
- "does <hotel> allow dogs" / "does <hotel> have parking and how much is it"
- "what amenities does <hotel> have" / "does <hotel> have a pool"
- "is <hotel> good for <main occasion>"
- "<hotel> vs <top comp-set hotel>"
- "what's the cancellation policy at <hotel>"
- "is <hotel> accessible for wheelchair users"
- "how do i book <hotel>" (which channel does the answer send people to?)
- "what restaurants are at <hotel>"

Deeper method, with the evidence behind each rule: `knowledge/method/prompt-research.md`.
