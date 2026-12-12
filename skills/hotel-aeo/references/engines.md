# Engines, locations and samples

## The engines

| Engine id | How it's collected | Location control | What it stands for |
|---|---|---|---|
| `claude-api` | Anthropic API, web search tool | city/region/country/timezone | Claude with search; close to, not the same as, claude.ai |
| `chatgpt-api` | OpenAI Responses API, `web_search` tool | city/region/country/timezone | ChatGPT search; the app adds its own instructions and personalisation |
| `perplexity-api` | Perplexity Agent API, `web_search` tool | city/region/country + coordinates | Perplexity |
| `gemini-api` | Gemini API, Google Search grounding | none documented: answers come from one default location; label it | Gemini app |
| `google-aimode` | SerpApi `google_ai_mode` | SerpApi `location` + `gl`/`hl` | Google AI Mode tab |
| `google-aioverview` | SerpApi `google` (the AI Overview block, when Google shows one) | SerpApi `location` + `gl`/`hl` | the AI Overview above search results |
| `*-app` | by hand, from the paste pack | VPN or a person in that market | what guests actually see |

The same SerpApi key runs `google_hotels.py` (Google's hotel booking options; see `bookability.md`).

Copilot, Meta AI and Grok have no suitable public API: collect them by hand (`copilot-app`, `meta-app`, `grok-app`) if the hotel's guests use them. Copilot answers from Bing's index, so Bing Places and Bing Webmaster Tools matter for it.

Also check **booking surfaces inside the assistants**: OTA apps and integrations in ChatGPT (Booking.com, Expedia and others), hotel booking in Perplexity, Google's hotel results in AI Mode. Ask 5 high-priority prompts in each, note whether the hotel appears and which channel the booking would go through. Record these in `AUDIT/bookability.md`; they change fast, so date every observation.

Provider APIs change often (endpoints, model names, response shapes). `collect.py` reads model names from `engines.json` and parses responses defensively, but before a big run do a smoke test: `collect.py AUDIT --limit 2`, open the saved answers, and check the text is complete and the sources are there. If an engine's sources come back empty while its text is clearly search-based, the parser needs updating; don't score it.

## API vs app

API answers miss the app's own system prompt, memory, personalisation and some search behaviour. They are the only way to get hundreds of answers per location, so use both:

- API engines for the full prompt set × locations × samples (the main numbers).
- Apps for the high-priority prompts from the top feeder market (the calibration).

In the report, show the app vs API comparison on the shared prompts: same hotels recommended? same order? same links? If they differ a lot for an engine, present that engine's API numbers as directional.

Rules for hand collection: consumer app or site, logged in, in a temporary/private chat (ChatGPT: Temporary Chat) so history doesn't steer it; location set by a VPN or a person in that market; copy with the app's copy button so links survive; save as `AUDIT/answers/<engine>-app/<location>/<id>.md`; put the date at the top.

## Samples

Answers vary between runs minutes apart. Collect each `high` priority prompt 3 times per engine per location (`--samples 3`) and the rest once. With 3 samples, report "recommended in 2 of 3" rather than yes/no, and use the spread between samples as the noise floor for reruns. For a deeper audit, go to 5 samples on the high-priority prompts.

## Sizes

| Run | Prompts | Engines | Locations | Samples (high / other) | Answers |
|---|---|---|---|---|---|
| standard | 100 (25 high) | 6 API | 4 | 3 / 1 | 100 + 2×25 = 150 per engine-location → 3,600 |
| deep | 150 (40 high) | 6 API | 5 | 5 / 1 | 310 per engine-location → 9,300 |
| app calibration | 25 high | 6 apps | 1 | 1 | 150, by hand (about 3 to 4 hours) |

`collect.py --dry-run` prints the exact count. Costs depend on the models and how much each answer searches; collect 2 prompts per engine (`--limit 2`), look at the usage your provider dashboards show, and multiply. Labelling with `label_answers.py` adds one model call per answer. Tell the user the estimate and get a yes before the full run.

## Keep the raw answers

Every answer is a Markdown file with a header (engine, surface, model, location, sample, prompt id, date, status) and a `## Sources` list. Scoring, labelling and accuracy all re-read these files. Never edit an answer's text; fix the labels instead.

## Errors are not answers

`collect.py` skips writing answers that are empty, error text, or refusals, and logs them to `AUDIT/collect-errors.json`. Rerun to retry them. In hand-collected answers, delete and recollect anything that's an error, a login prompt, a half-finished answer, or about a different hotel with a similar name.

Deeper method: `knowledge/method/engines-and-collection.md`.
