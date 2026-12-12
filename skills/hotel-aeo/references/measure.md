# Measuring bookings from AI

Mentions are a means. Set up tracking so the rerun shows bookings and revenue.

## 1. AI referral traffic across site and booking engine

AI assistants send visits with referrers such as `chatgpt.com`, `chat.openai.com`, `perplexity.ai`, `gemini.google.com`, `copilot.microsoft.com`, `claude.ai`, and ChatGPT often tags links with `utm_source=chatgpt.com` or `utm_source=openai`.

- **GA4**: create a channel group with an "AI assistants" channel: Session source matches regex `chatgpt\.com|chat\.openai\.com|openai|perplexity\.ai|gemini\.google\.com|copilot\.microsoft\.com|claude\.ai`, placed above Referral.
- **Cross-domain tracking**: the booking engine is usually another domain. Without cross-domain measurement (GA4 → Data streams → Configure tag settings → Configure your domains, listing both the site and the booking engine host), every booking is credited to the hotel's own site as a referral and the AI source is lost. Most booking engines (SynXis, Cloudbeds, Mews, SiteMinder and others) support a GA4 measurement ID and cross-domain linking; ask the vendor if unsure.
- **Booking as a key event**: the booking engine's confirmation (`purchase` with revenue) marked as a key event, so bookings and revenue can be split by channel.

Menus move; if you can't check the current menus, say so. Google AI Mode and AI Overview clicks arrive as ordinary Google organic traffic and can't be separated; measure those surfaces by the answers.

## 2. Ask the guest

Add "ChatGPT or another AI assistant" to the "how did you hear about us" question in the booking engine (most support a custom question) and in the pre-arrival email or check-in form. Self-reported source catches what referrers miss, including guests who asked AI and then booked by phone or on an OTA.

## 3. PMS and channel mix

Record the baseline channel mix for the last 90 days from the PMS or channel manager: direct web, phone/email, each OTA, GDS. AI work that improves direct links should show up as a higher direct share, not only as AI referrals.

## 4. AI crawler hits in server logs

If the host allows log export (or via Cloudflare, Netlify, Vercel views):

```bash
grep -Eio "OAI-SearchBot|ChatGPT-User|GPTBot|PerplexityBot|Perplexity-User|Claude-SearchBot|Claude-User|ClaudeBot|bingbot|Googlebot|DuckAssistBot|MistralAI-User" access.log | sort | uniq -c | sort -rn
grep -Ei "ChatGPT-User|Perplexity-User|Claude-User|MistralAI-User" access.log | awk '{print $7}' | sort | uniq -c | sort -rn | head -30
```

The second list is the pages AI reads when a person asks about the hotel right now. User agents can be faked; verify against each vendor's IP ranges for firm numbers.

## 5. Softer signals

Branded search impressions in Search Console, direct traffic, and GBP insights (calls, website clicks, direction requests). Supporting evidence only.

## Write it down

A "Measurement" section in `AUDIT/report.md`: what's tracked, where, and the baseline numbers, so the rerun can compare.
