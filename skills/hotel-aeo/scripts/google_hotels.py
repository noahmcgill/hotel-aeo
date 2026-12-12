#!/usr/bin/env python3
"""Google Hotels check: is the hotel's own site bookable on Google, at what price, through which booking path?

Usage:
  python3 google_hotels.py AUDIT --dry-run                  # count SerpApi calls; sends nothing
  python3 google_hotels.py AUDIT                            # the hotel and its comp set, 3 default date pairs
  python3 google_hotels.py AUDIT --dates 2027-03-12:2027-03-14,2027-03-16:2027-03-17,2027-07-02:2027-07-04
  python3 google_hotels.py AUDIT --hotels brand             # only the audited hotel

For each hotel and date pair it reads Google's booking options for the property (SerpApi engine
google_hotels, property details) and records: whether the hotel's own site is listed ("official"), in the
featured slots or the full list, the official price vs the cheapest other option, which OTAs appear, and where
the official link really goes (the booking engine or connectivity partner behind the hotel's Google feed).

Needs SERPAPI_API_KEY. Uses about 1 search per hotel (to find it, cached afterwards) plus 1 per date pair.
Writes AUDIT/google-hotels.json and raw responses under AUDIT/google-hotels-raw/.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect  # noqa: E402  (http_json)
from common import competitors, load_json  # noqa: E402
from site_check import BOOKING_VENDORS  # noqa: E402

ENDPOINT = "https://serpapi.com/search.json"
# Companies that connect hotels' rates to Google (CRS, channel managers, switches), on top of booking engines.
CONNECTIVITY = {
    "derbysoft.com": "DerbySoft", "derbysoftca.com": "DerbySoft", "derbysoftsec.com": "DerbySoft",
    "dhisco.com": "DHISCO", "pegs.com": "Pegasus", "pegasus.io": "Pegasus", "rategain.com": "RateGain",
    "sabre.com": "Sabre", "amadeus-hospitality.com": "Amadeus", "travelclick.net": "Amadeus (TravelClick)",
    "siteminder.com": "SiteMinder", "bookingsuite.com": "Booking.com BookingSuite", "hotelinking.com": "Hotelinking",
    "roiback.com": "Roiback", "mirai.com": "Mirai", "hotetec.com": "Hotetec", "bookassist.com": "Bookassist",
}
OTA_HINTS = ("booking.com", "expedia", "hotels.com", "agoda", "trip.com", "priceline", "orbitz", "travelocity",
             "hotwire", "vrbo", "kayak", "trivago", "super.com", "snaptravel", "ebookers", "lastminute", "tripadvisor")


def norm_name(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())
    return [w for w in s.split() if w not in ("the", "hotel", "inn", "and", "a", "of", "at", "by")]


def name_score(target_names, candidate):
    cand = set(norm_name(candidate))
    best = 0.0
    for t in target_names:
        tw = set(norm_name(t))
        if tw and cand:
            best = max(best, len(tw & cand) / len(tw))
    return best


def default_dates(today=None):
    """A weekend ~3 weeks out (Fri-Sun), a weekday night ~3 weeks out (Tue-Wed), a weekend ~8 weeks out."""
    today = today or datetime.date.today()

    def next_weekday(d, wd):
        return d + datetime.timedelta(days=(wd - d.weekday()) % 7)

    fri = next_weekday(today + datetime.timedelta(days=21), 4)
    tue = next_weekday(today + datetime.timedelta(days=21), 1)
    fri8 = next_weekday(today + datetime.timedelta(days=56), 4)
    return [(fri, fri + datetime.timedelta(days=2)), (tue, tue + datetime.timedelta(days=1)),
            (fri8, fri8 + datetime.timedelta(days=2))]


def parse_dates(arg):
    out = []
    for pair in arg.split(","):
        a, b = pair.split(":")
        out.append((datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)))
    return out


def decode_link(link):
    """Where a Google booking link really goes. Returns {"kind", "destination", "host"}.
    kind: 'ad' for google.com/aclk (Google's ad-click redirect), 'lodging' for google.com/travel/lodging/clk,
    'direct' for anything else. The ad-vs-free reading is an inference from the URL, not a documented field."""
    if not link:
        return {"kind": "none", "destination": "", "host": ""}
    u = urllib.parse.urlparse(link)
    q = urllib.parse.parse_qs(u.query)
    kind = "direct"
    if u.netloc.endswith("google.com"):
        kind = "ad" if u.path.startswith("/aclk") else "lodging" if "/lodging/clk" in u.path else "google"
    dest = link if kind == "direct" else ""
    for key in ("pcurl", "adurl", "url", "q", "dest"):
        v = (q.get(key) or [""])[0]
        if v.startswith("http"):
            dest = urllib.parse.unquote(v)
            break
    host = urllib.parse.urlparse(dest).netloc.lower().removeprefix("www.") if dest else ""
    return {"kind": kind, "destination": dest, "host": host}


def vendor_for(host, own_hosts):
    if not host:
        return ""
    if any(host == h or host.endswith("." + h) for h in own_hosts):
        return "hotel's own site or booking engine"
    for table in (BOOKING_VENDORS, CONNECTIVITY):
        for dom, name in table.items():
            if host == dom or host.endswith("." + dom):
                return name
    return ""


def money(entry, key):
    v = entry.get(key) or {}
    for k in ("extracted_lowest", "extracted_before_taxes_fees"):
        if isinstance(v.get(k), (int, float)):
            return float(v[k])
    return None


def parse_details(data, hotel_names, own_hosts):
    """Summarise one property-details response for one date pair."""
    entries = []
    for slot in ("featured_prices", "prices"):
        for e in data.get(slot) or []:
            if not isinstance(e, dict):
                continue
            src = e.get("source", "")
            if "official" in e:
                official, by = bool(e["official"]), "flag"
            else:
                official, by = name_score(hotel_names, src) >= 0.99 and not any(h in src.lower() for h in OTA_HINTS), "name"
            link = decode_link(e.get("link", ""))
            entries.append({
                "slot": "featured" if slot == "featured_prices" else "listed", "source": src,
                "official": official, "official_by": by,
                "total": money(e, "total_rate"), "per_night": money(e, "rate_per_night"),
                "free_cancellation": e.get("free_cancellation"),
                "link_kind": link["kind"], "destination_host": link["host"],
                "destination_vendor": vendor_for(link["host"], own_hosts),
            })
    official = [e for e in entries if e["official"]]
    others = [e for e in entries if not e["official"]]

    def cheapest(es, key):
        priced = [e for e in es if e[key] is not None]
        return min(priced, key=lambda e: e[key]) if priced else None

    key = "total" if any(e["total"] is not None for e in entries) else "per_night"
    off, oth = cheapest(official, key), cheapest(others, key)
    gap = None
    if off and oth:
        gap = {"official": off[key], "cheapest_other": oth[key], "cheapest_other_source": oth["source"],
               "difference": round(off[key] - oth[key], 2),
               "difference_pct": round(100 * (off[key] - oth[key]) / oth[key], 1) if oth[key] else None,
               "basis": key}
    return {
        "options": len(entries), "sources": sorted({e["source"] for e in entries}),
        "official_featured": any(e["slot"] == "featured" for e in official),
        "official_listed": any(e["slot"] == "listed" for e in official),
        "official_link_kinds": sorted({e["link_kind"] for e in official}),
        "official_destinations": sorted({(e["destination_host"], e["destination_vendor"]) for e in official if e["destination_host"]}),
        "official_detected_by": sorted({e["official_by"] for e in official}),
        "price_gap": gap, "entries": entries,
    }


def property_facts(data):
    keep = ("name", "link", "type", "address", "phone", "hotel_class", "check_in_time", "check_out_time",
            "overall_rating", "reviews", "location_rating", "amenities", "excluded_amenities", "typical_price_range")
    facts = {k: data.get(k) for k in keep if data.get(k) not in (None, "", [])}
    facts["nearby_places"] = [{"name": p.get("name"), "transportations": p.get("transportations")}
                               for p in (data.get("nearby_places") or [])[:8] if isinstance(p, dict)]
    return facts


def serp(params, key):
    p = dict(params, engine="google_hotels", api_key=key)
    data = collect.http_json("GET", ENDPOINT + "?" + urllib.parse.urlencode(p), {})
    collect.serpapi_account_error(data)
    return data


def write_skipped(folder, reason):
    """Record that the check didn't run, so the report says so instead of reading it as 'no official option'."""
    out = os.path.join(folder, "google-hotels.json")
    json.dump({"skipped": reason, "checked_at": datetime.date.today().isoformat()}, open(out, "w"), indent=1)
    print(f"Google Hotels check skipped: {reason}. Recorded in {out}; the rest of the audit can go on.")


def find_property(name, names, city, base, key):
    """Search for the hotel and return (property_token, matched_name, response). Google sometimes answers an
    exact hotel query with the property itself; otherwise pick the best name match from the results."""
    query = f"{name} {city}".strip()
    data = serp(dict(base, q=query), key)
    if data.get("featured_prices") or data.get("prices") or (data.get("name") and not data.get("properties")):
        # The query landed on the property itself. Keep its token, or failing that, reuse the query.
        return data.get("property_token") or f"q:{query}", data.get("name", name), data
    best, best_score = None, 0.0
    for p in data.get("properties") or []:
        s = name_score(names, p.get("name", ""))
        if s > best_score:
            best, best_score = p, s
    if best and best_score >= 0.6 and best.get("property_token"):
        return best["property_token"], best.get("name", ""), data
    return None, None, data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--dates", help="comma-separated check-in:check-out pairs (YYYY-MM-DD:YYYY-MM-DD)")
    ap.add_argument("--hotels", default="all", help="'all' (hotel + comp set) or 'brand'")
    ap.add_argument("--adults", type=int, default=2)
    ap.add_argument("--currency", default="USD")
    ap.add_argument("--gl", help="country to search as (default: the destination's country)")
    ap.add_argument("--hl", default="en")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    folder = args.folder
    brand = load_json(os.path.join(folder, "brand.json"))
    cfg = brand.get("google_hotels") or {}
    dates = parse_dates(args.dates) if args.dates else (
        [(datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)) for a, b in cfg["dates"]] if cfg.get("dates") else default_dates())
    dest = brand.get("destination") or {}
    city = ", ".join(x for x in (dest.get("city"), dest.get("region")) if x)
    gl = (args.gl or cfg.get("gl") or dest.get("country") or "us").lower()
    currency = cfg.get("currency", args.currency)
    own_hosts = [h for h in [brand.get("domain", "")] + list(brand.get("booking_hosts", [])) if h]
    own_hosts = [re.sub(r"^https?://", "", h).strip("/").removeprefix("www.").lower() for h in own_hosts]

    hotels = {brand["brand"]: {"names": [brand["brand"]] + list(brand.get("aliases", [])), "is_brand": True}}
    if args.hotels == "all":
        for n, v in competitors(brand).items():
            hotels[n] = {"names": [n] + list(v["aliases"]), "is_brand": False}

    tok_path = os.path.join(folder, "google-hotels-tokens.json")
    tokens = load_json(tok_path, {}) if os.path.exists(tok_path) else {}
    tokens.update(cfg.get("property_tokens") or {})
    lookups = sum(1 for n in hotels if n not in tokens)
    calls = lookups + len(hotels) * len(dates)
    print(f"{len(hotels)} hotels x {len(dates)} date pairs: about {calls} SerpApi searches "
          f"({lookups} to find properties, cached after). Dates: " +
          ", ".join(f"{a}:{b}" for a, b in dates) + f". Searching as gl={gl}, {currency}.")
    if args.dry_run:
        print("Dry run: nothing sent.")
        return 0
    key = os.environ.get("SERPAPI_API_KEY")
    if not key:
        write_skipped(folder, "SERPAPI_API_KEY is not set")
        return 0

    raw_dir = os.path.join(folder, "google-hotels-raw")
    os.makedirs(raw_dir, exist_ok=True)
    report = {"checked_at": datetime.date.today().isoformat(), "gl": gl, "currency": currency,
              "adults": args.adults, "dates": [[str(a), str(b)] for a, b in dates], "hotels": {}}
    for name, h in hotels.items():
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        first = dates[0]
        base = {"check_in_date": str(first[0]), "check_out_date": str(first[1]), "adults": args.adults,
                "currency": currency, "gl": gl, "hl": args.hl}
        entry = {"is_brand": h["is_brand"], "dates": {}}
        try:
            if name not in tokens:
                tok, matched, data = find_property(name, h["names"], city, base, key)
                json.dump(data, open(os.path.join(raw_dir, f"{slug}-search.json"), "w"), default=str)
                if not tok:
                    entry["error"] = "not found on Google Hotels (check the name, or add its property_token to brand.json google_hotels.property_tokens)"
                    report["hotels"][name] = entry
                    print(f"  {name}: not found")
                    continue
                tokens[name] = tok
                entry["matched_name"] = matched
                json.dump(tokens, open(tok_path, "w"), indent=1)
            for a, b in dates:
                tok = tokens[name]
                ident = {"q": tok[2:]} if tok.startswith("q:") else {"property_token": tok}
                data = serp(dict(base, check_in_date=str(a), check_out_date=str(b), **ident), key)
                json.dump(data, open(os.path.join(raw_dir, f"{slug}-{a}.json"), "w"), default=str)
                if "facts" not in entry:
                    entry["facts"] = property_facts(data)
                entry["dates"][f"{a}:{b}"] = parse_details(data, h["names"], own_hosts if h["is_brand"] else [])
        except Exception as e:
            why = collect.key_problem(e)
            if why:
                write_skipped(folder, why)
                return 0
            entry["error"] = str(e)[:500]
        report["hotels"][name] = entry

    report["summary"], report["problems"] = summarise(report, brand["brand"])
    out = os.path.join(folder, "google-hotels.json")
    json.dump(report, open(out, "w"), indent=1, default=list)

    print(f"\n{'hotel':<28} {'dates with official option':<28} {'official vs cheapest other'}")
    for name, s in report["summary"].items():
        print(f"{name[:27]:<28} {s['official_dates']:<28} {s['gap_text']}")
    if report["problems"]:
        print("\nFindings:")
        for p in report["problems"]:
            print(" -", p)
    print(f"\nSaved {out}. The 'official' flag and the featured-vs-list split come from Google's data via SerpApi; "
          "spot-check one date on google.com before reporting.")
    return 0


def summarise(report, me):
    summary, problems = {}, []
    for name, e in report["hotels"].items():
        ds = e.get("dates", {})
        n = len(ds)
        with_off = [d for d, r in ds.items() if r["official_featured"] or r["official_listed"]]
        gaps = [r["price_gap"] for r in ds.values() if r["price_gap"]]
        dearer = [g for g in gaps if g["difference"] > 0]
        summary[name] = {
            "official_dates": f"{len(with_off)}/{n}" + (" (error)" if e.get("error") else ""),
            "official_featured_dates": sum(1 for r in ds.values() if r["official_featured"]),
            "official_dearer_dates": f"{len(dearer)}/{len(gaps)}",
            "gap_text": ("; ".join(f"{g['difference']:+.0f} vs {g['cheapest_other_source']}" for g in gaps) or "-"),
            "destinations": sorted({f"{h} ({v or 'unknown vendor'})" for r in ds.values() for h, v in r["official_destinations"]}),
        }
    b = summary.get(me)
    if b and not report["hotels"][me].get("error"):
        e = report["hotels"][me]
        n = len(e["dates"])
        k = int(b["official_dates"].split("/")[0])
        if k == 0:
            problems.append(f"Google lists no official booking option for {me} on any of {n} date pairs: guests "
                            "(and Google's AI answers) only see OTAs. Ask the booking engine vendor whether Google "
                            "free booking links are switched on.")
        elif k < n:
            problems.append(f"{me}'s official booking option appears on {k} of {n} date pairs only: likely a rate or "
                            "availability mapping problem in the Google feed. Ask the booking engine vendor.")
        if b["official_dearer_dates"].split("/")[0] not in ("0",):
            problems.append(f"{me}'s official price is higher than the cheapest other option on "
                            f"{b['official_dearer_dates']} dates ({b['gap_text']}). AI answers tend to repeat the cheapest price.")
        if k and b["official_featured_dates"] == 0:
            problems.append(f"{me}'s official option is never in Google's featured slots, only in the full list.")
        if b["destinations"]:
            problems.append(f"{me}'s official Google link goes to: {', '.join(b['destinations'])}.")
        comp = {n_: s for n_, s in summary.items() if n_ != me and not report["hotels"][n_].get("error")}
        if comp:
            have = sum(1 for s in comp.values() if not s["official_dates"].startswith("0/"))
            problems.append(f"{have} of {len(comp)} comp-set hotels have an official booking option on Google.")
    elif b:
        problems.append(f"{me}: {report['hotels'][me]['error']}")
    return summary, problems


if __name__ == "__main__":
    sys.exit(main())
