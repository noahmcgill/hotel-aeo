#!/usr/bin/env python3
"""Score a folder of AI answers for one hotel against its comp set. Standard library only.

Usage: python3 score_answers.py AUDIT [--answers AUDIT/answers-<date>] [--out FILE]

Reads AUDIT/brand.json, AUDIT/prompts.md, every answer file and AUDIT/labels.json (from label_answers.py).
Writes AUDIT/results.json (results-<answers folder>.json for other folders) and prints the headline table.

Without labels it reports names found in text (mentions), citations and link channels. With labels it adds
recommendations, first place, share of voice, direct-link rate and consistency across samples.
"""
import argparse
import collections
import json
import os
import re
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import competitors, iter_answers, load_json, load_prompts, results_name, split_header  # noqa: E402

# Domain -> channel class. brand.json "intermediaries" adds to or overrides these.
DEFAULT_CHANNELS = {
    "booking.com": "ota", "expedia.com": "ota", "expedia.co.uk": "ota", "expedia.ca": "ota", "hotels.com": "ota",
    "agoda.com": "ota", "trip.com": "ota", "priceline.com": "ota", "orbitz.com": "ota", "travelocity.com": "ota",
    "hotwire.com": "ota", "vrbo.com": "ota", "airbnb.com": "ota", "airbnb.co.uk": "ota", "ebookers.com": "ota",
    "lastminute.com": "ota", "hostelworld.com": "ota", "travelzoo.com": "ota", "snaptravel.com": "ota",
    "kayak.com": "metasearch", "kayak.co.uk": "metasearch", "trivago.com": "metasearch", "momondo.com": "metasearch",
    "skyscanner.com": "metasearch", "skyscanner.net": "metasearch", "hotelscombined.com": "metasearch",
    "google.com/travel": "metasearch", "google.com/hotels": "metasearch",
    "tripadvisor.com": "review", "tripadvisor.co.uk": "review", "yelp.com": "review", "trustpilot.com": "review",
    "google.com/maps": "maps", "maps.google.com": "maps", "goo.gl": "maps", "maps.app.goo.gl": "maps",
    "maps.apple.com": "maps", "bing.com/maps": "maps",
    "mrandmrssmith.com": "affiliation", "tablethotels.com": "affiliation", "slh.com": "affiliation",
    "relaischateaux.com": "affiliation", "designhotels.com": "affiliation", "historichotels.org": "affiliation",
    "guide.michelin.com": "affiliation", "forbestravelguide.com": "affiliation", "preferredhotels.com": "affiliation",
    "reddit.com": "social", "youtube.com": "social", "youtu.be": "social", "tiktok.com": "social",
    "instagram.com": "social", "facebook.com": "social", "pinterest.com": "social", "x.com": "social",
    "cntraveler.com": "press", "travelandleisure.com": "press", "timeout.com": "press", "nytimes.com": "press",
    "theinfatuation.com": "press", "lonelyplanet.com": "press", "fodors.com": "press", "frommers.com": "press",
    "afar.com": "press", "thepointsguy.com": "press", "telegraph.co.uk": "press", "theguardian.com": "press",
    "usnews.com": "press", "forbes.com": "press", "vogue.com": "press", "eater.com": "press",
    "wikipedia.org": "reference", "wikivoyage.org": "reference",
}

URL_RE = re.compile(r"https?://[^\s)\]>\"'<]+")
LABEL_RE = re.compile(r"[(\[]\s*((?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,})(?:/[^\s)\]]*)?\s*[)\]]", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")


def name_pattern(name):
    return re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])", re.I)


def domain_of(url):
    host = urlparse(url).netloc.lower().split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def host(value):
    value = (value or "").strip()
    return domain_of(value if re.match(r"^[a-z][a-z0-9+.-]*://", value, re.I) else "https://" + value.lstrip("/"))


def owned_by(d, h):
    return bool(h) and (d == h or d.endswith("." + h))


def sentence_at(text, pos):
    start = 0
    for m in SENTENCE_END.finditer(text):
        if m.end() <= pos:
            start = m.end()
        elif m.start() >= pos:
            return text[start:m.start()]
    return text[start:]


def confusable_terms(entries):
    terms = []
    for e in entries or []:
        if isinstance(e, str):
            terms.append(e)
        elif isinstance(e, dict):
            terms += [e.get("name") or "", e.get("domain") or ""] + list(e.get("terms") or [])
    return [t.strip().lower() for t in terms if t and t.strip()]


class Channels:
    def __init__(self, brand, comp):
        self.own = [host(brand.get("domain", ""))] + [host(h) for h in brand.get("booking_hosts", [])]
        be = (brand.get("booking_engine") or {}).get("url")
        if be:
            self.own.append(domain_of(be))
        self.own = [h for h in dict.fromkeys(self.own) if h]
        self.comp = {name: host(v["domain"]) for name, v in comp.items() if v.get("domain")}
        table = dict(DEFAULT_CHANNELS)
        for k, v in (brand.get("intermediaries") or {}).items():
            if k != "comment" and isinstance(v, str):
                table[k.lower().removeprefix("www.")] = v
        # Longest rule first, so "google.com/maps" wins over a plain "google.com".
        self.rules = sorted(table.items(), key=lambda kv: -len(kv[0]))

    def classify(self, url):
        d = domain_of(url) if "://" in url else host(url)
        path = urlparse(url).path.lower() if "://" in url else ""
        if any(owned_by(d, h) for h in self.own):
            return "own"
        if any(owned_by(d, h) for h in self.comp.values()):
            return "comp_set"
        for rule, cls in self.rules:
            rdom, _, rpath = rule.partition("/")
            if owned_by(d, rdom) and (not rpath or path.startswith("/" + rpath)):
                return cls
        if re.search(r"(^|\.)(visit|discover|explore)[a-z-]*\.", d) or ".gov" in d or "tourism" in d:
            return "tourism"
        return "other"


def pct(n, d):
    return f"{n}/{d}" if d else "0/0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="the audit folder")
    ap.add_argument("--answers", help="answers folder (default <folder>/answers)")
    ap.add_argument("--labels", help="labels file (default labels.json, or labels-<answers folder>.json)")
    ap.add_argument("--out", help="results file (default results.json, or results-<answers folder>.json)")
    args = ap.parse_args()

    folder = args.folder
    answers_dir = args.answers or os.path.join(folder, "answers")
    brand = load_json(os.path.join(folder, "brand.json"))
    prompts = load_prompts(os.path.join(folder, "prompts.md"))
    labels_path = args.labels or results_name(folder, answers_dir, "labels")
    labels = load_json(labels_path, {"answers": {}}).get("answers", {}) if os.path.exists(labels_path) else {}
    out_path = args.out or results_name(folder, answers_dir, "results")

    me = brand["brand"]
    comp = competitors(brand)
    tracked = {me: {"domain": host(brand.get("domain", "")), "aliases": brand.get("aliases", [])}}
    tracked.update({n: {"domain": host(v["domain"]), "aliases": v["aliases"]} for n, v in comp.items()})
    patterns = {n: [name_pattern(n)] + [name_pattern(a) for a in v["aliases"]] for n, v in tracked.items()}
    not_me = confusable_terms(brand.get("not_confused_with"))
    canonical = {}
    for n, v in tracked.items():
        for k in [n] + list(v["aliases"]) + ([v["domain"]] if v["domain"] else []):
            canonical.setdefault(k.strip().lower(), n)
    channels = Channels(brand, comp)

    rows, unmatched = [], collections.Counter()
    for key, engine, loc, pid, sample, path in iter_answers(answers_dir):
        meta, text = split_header(open(path, encoding="utf-8", errors="replace").read())
        prose_src = re.split(r"\n## (?:Sources|Cited inline)\n", text)[0]
        prose = URL_RE.sub(lambda m: " " * len(m.group(0)), prose_src)
        cite_labels = [m.group(1) for m in LABEL_RE.finditer(prose)]
        prose = LABEL_RE.sub(lambda m: " " * len(m.group(0)), prose)
        firsts, ignored = {}, []
        for name, pats in patterns.items():
            hits = []
            for p in pats:
                for m in p.finditer(prose):
                    if name == me and any(t in sentence_at(prose, m.start()).lower() for t in not_me):
                        ignored.append(sentence_at(prose, m.start()).strip()[:120])
                        continue
                    hits.append(m.start())
            if hits:
                firsts[name] = min(hits)
        named = sorted(firsts, key=firsts.get)
        urls = list(dict.fromkeys(u.rstrip(".,;:") for u in URL_RE.findall(text)))
        domains = sorted(set([domain_of(u) for u in urls if domain_of(u)] + [host(lb) for lb in cite_labels]))
        url_channels = collections.Counter(channels.classify(u) for u in urls)
        p = prompts.get(pid, {})
        surface = meta.get("surface") or ("app" if engine.endswith("-app") else "api")
        row = {
            "key": key, "engine": engine, "surface": surface, "location": loc, "id": pid, "sample": sample,
            "prompt": p.get("prompt", meta.get("prompt", "")),
            "cohort": p.get("cohort") or ("branded" if pid.startswith("b") else ""),
            "words": p.get("words", ""), "priority": p.get("priority", ""), "lang": p.get("lang", ""),
            "model": meta.get("model", ""), "collected_at": meta.get("collected_at", meta.get("date", "")),
            "named_in_order": named, "brand_named": me in firsts,
            "own_site_cited": any(channels.classify(u) == "own" for u in urls) or any(
                any(owned_by(host(lb), h) for h in channels.own) for lb in cite_labels),
            "cited_domains": domains, "url_channels": dict(url_channels), "searched": bool(urls or cite_labels),
            "mentions_skipped_as_other_property": ignored,
        }
        lab = labels.get(key)
        if lab and not lab.get("error"):
            if lab.get("is_answer") is False:
                row["not_an_answer"] = True
            recs, brand_links = [], []
            for r in lab.get("recommended", []):
                nm = r.get("name", "") if isinstance(r, dict) else str(r)
                c = canonical.get(nm.strip().lower())
                if c is None:
                    unmatched[nm] += 1
                    c = nm
                if c not in recs:
                    recs.append(c)
                if c == me and isinstance(r, dict):
                    brand_links += r.get("links", [])
            row["recommended"] = recs
            row["label_checked"] = bool(lab.get("checked"))
            row["brand_claims"] = lab.get("brand_claims", [])
            row["reason_not_recommended"] = lab.get("reason_not_recommended", "")
            if me in recs:
                link_classes = [channels.classify(u) for u in brand_links]
                row["brand_links"] = brand_links
                row["brand_link_channel"] = ("direct" if "own" in link_classes else
                                             "ota_only" if link_classes and all(c in ("ota", "metasearch") for c in link_classes) else
                                             "other_only" if link_classes else "none")
        rows.append(row)

    rows = [r for r in rows if not r.get("not_an_answer")]
    disc = [r for r in rows if r["cohort"] != "branded"]
    labelled = [r for r in disc if "recommended" in r]

    def stats(rs):
        lr = [r for r in rs if "recommended" in r]
        s = {"answers": len(rs), "named": pct(sum(r["brand_named"] for r in rs), len(rs)),
             "own_site_cited": pct(sum(r["own_site_cited"] for r in rs), len(rs))}
        if lr:
            mine = [r for r in lr if me in r["recommended"]]
            s["recommended"] = pct(len(mine), len(lr))
            s["first"] = pct(sum(1 for r in lr if r["recommended"][:1] == [me]), len(lr))
            s["direct_link"] = pct(sum(1 for r in mine if r.get("brand_link_channel") == "direct"), len(mine))
            s["ota_only_link"] = pct(sum(1 for r in mine if r.get("brand_link_channel") == "ota_only"), len(mine))
        return s

    summary = {"brand": me, "answers_dir": answers_dir, "labels_file": labels_path if labels else None,
               "discovery_answers": len(disc), "labelled": pct(len(labelled), len(disc)),
               "labels_checked_by_hand": sum(1 for r in labelled if r.get("label_checked")),
               "overall": stats(disc)}
    for field in ("engine", "surface", "location", "cohort", "words", "priority", "lang"):
        groups = collections.defaultdict(list)
        for r in disc:
            groups[r[field] or "untagged"].append(r)
        summary[f"by_{field}"] = {k: stats(v) for k, v in sorted(groups.items())}
    summary["by_engine_location"] = {f"{e} @ {l}": stats(v)
                                     for (e, l), v in sorted(_group(disc, ("engine", "location")).items())}

    if labelled:
        all_recs = collections.Counter(b for r in labelled for b in r["recommended"])
        total = sum(all_recs.values())
        summary["share_of_voice"] = {b: f"{100 * c / total:.1f}% ({c})" for b, c in all_recs.most_common(25)} if total else {}
        # Properties recommended instead of the hotel, or ranked above it.
        summary["recommended_ahead_of_brand"] = dict(collections.Counter(
            b for r in labelled
            for b in (r["recommended"][:r["recommended"].index(me)] if me in r["recommended"] else r["recommended"])
        ).most_common(20))
        summary["untracked_recommended_2plus"] = {b: c for b, c in all_recs.items() if b not in tracked and c >= 2}
        summary["vacancy"] = pct(sum(1 for r in labelled if not r["recommended"]), len(labelled))
        summary["vacant_prompts"] = sorted({r["id"] for r in labelled if not r["recommended"]})
        mine = [r for r in labelled if me in r["recommended"]]
        summary["brand_link_channels_when_recommended"] = dict(collections.Counter(
            r.get("brand_link_channel", "none") for r in mine))
        # Consistency across samples, per prompt x engine x location.
        cons = {}
        for (pid, e, l), rs in _group(labelled, ("id", "engine", "location")).items():
            if len(rs) > 1:
                cons[f"{pid} | {e} | {l}"] = f"{sum(1 for r in rs if me in r['recommended'])}/{len(rs)}"
        summary["consistency"] = cons
        if cons:
            vals = [tuple(map(int, v.split("/"))) for v in cons.values()]
            summary["consistency_summary"] = {
                "every_sample": sum(1 for a, b in vals if a == b), "some_samples": sum(1 for a, b in vals if 0 < a < b),
                "no_sample": sum(1 for a, b in vals if a == 0), "groups": len(vals)}
        summary["reasons_given_when_named_not_recommended"] = dict(collections.Counter(
            r["reason_not_recommended"].lower() for r in labelled
            if r["brand_named"] and me not in r["recommended"] and r.get("reason_not_recommended")).most_common(15))
        summary["recommended_names_matching_no_tracked_hotel"] = dict(unmatched.most_common(30))

    third = collections.Counter(d for r in disc for d in r["cited_domains"])
    summary["top_cited_domains"] = [[d, c, channels.classify("https://" + d)] for d, c in third.most_common(25)]
    ch = collections.Counter()
    for r in disc:
        ch.update(r["url_channels"])
    summary["link_channels_all_answers"] = dict(ch.most_common())
    summary["link_channels_by_engine"] = {e: dict(sum((collections.Counter(r["url_channels"]) for r in rs), collections.Counter()))
                                          for e, rs in sorted(_group(disc, ("engine",)).items())}
    # How often each engine gave no answer at all (for google-aioverview: Google showed no AI Overview).
    import collect  # noqa: E402  (log_path only; sends nothing)
    lp = collect.log_path(folder, answers_dir)
    if os.path.exists(lp):
        last = {}
        for line in open(lp, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            last[e["key"]] = e["status"]
        shown = collections.defaultdict(lambda: {"answered": 0, "no_answer": 0})
        for k, st in last.items():
            parts = k.split("/")
            pid = parts[-1].split("-s")[0]
            if st in ("ok", "no_answer") and not pid.startswith("b"):
                shown[f"{parts[0]} @ {parts[1]}" if len(parts) > 2 else parts[0]]["answered" if st == "ok" else "no_answer"] += 1
        summary["answer_shown_by_engine_location"] = {
            k: f"{v['answered']}/{v['answered'] + v['no_answer']}" for k, v in sorted(shown.items()) if v["no_answer"]}
    sk = os.path.join(folder, "engines-skipped.json")
    if os.path.exists(sk):
        summary["engines_skipped"] = {e: v.get("reason", "") for e, v in json.load(open(sk)).items()}
    gh = os.path.join(folder, "google-hotels.json")
    if os.path.exists(gh) and json.load(open(gh)).get("skipped"):
        summary["google_hotels_skipped"] = json.load(open(gh))["skipped"]
    branded = [r for r in rows if r["cohort"] == "branded"]
    summary["branded_answers"] = len(branded)
    summary["brand_claims_count"] = sum(len(r.get("brand_claims", [])) for r in rows)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"brand": me, "summary": summary, "answers": rows}, f, indent=1)

    o = summary["overall"]
    print(f"{me}: {len(disc)} discovery answers, {summary['labelled']} labelled.")
    print(f"  named {o['named']} | own site cited {o['own_site_cited']}" +
          (f" | recommended {o['recommended']} | first {o['first']} | direct link {o['direct_link']} "
           f"| OTA-only link {o['ota_only_link']}" if "recommended" in o else ""))
    print(f"\n{'engine @ location':<36} {'n':>5} {'named':>10} {'recommended':>12} {'first':>10} {'direct':>10}")
    for k, s in summary["by_engine_location"].items():
        print(f"{k:<36} {s['answers']:>5} {s['named']:>10} {s.get('recommended', '-'):>12} "
              f"{s.get('first', '-'):>10} {s.get('direct_link', '-'):>10}")
    if labelled:
        print("\nShare of voice:", ", ".join(f"{b} {v}" for b, v in list(summary["share_of_voice"].items())[:8]))
        if summary.get("consistency_summary"):
            c = summary["consistency_summary"]
            print(f"Consistency over {c['groups']} prompt/engine/location groups: recommended in every sample "
                  f"{c['every_sample']}, some {c['some_samples']}, none {c['no_sample']}.")
        if unmatched:
            print("\nNames in labels matching no tracked hotel (add real comp-set hotels to brand.json, or add "
                  "aliases):", ", ".join(f"{b} ({c})" for b, c in unmatched.most_common(10)))
    else:
        print("\nNo labels yet: run label_answers.py for recommendation, direct-link and consistency numbers.")
    if summary.get("answer_shown_by_engine_location"):
        print("Answer shown (e.g. Google showed an AI Overview):",
              ", ".join(f"{k} {v}" for k, v in summary["answer_shown_by_engine_location"].items()))
    for e, why in (summary.get("engines_skipped") or {}).items():
        print(f"Not collected: {e} ({why}). Say so in the report; its numbers are missing, not zero.")
    if summary.get("google_hotels_skipped"):
        print(f"Google Hotels check not run: {summary['google_hotels_skipped']}.")
    print("Top cited:", ", ".join(f"{d} [{c}] {n}" for d, n, c in summary["top_cited_domains"][:10]))
    print(f"\nSaved {out_path}.")


def _group(rows, fields):
    g = collections.defaultdict(list)
    for r in rows:
        g[tuple(r[f] for f in fields) if len(fields) > 1 else r[fields[0]]].append(r)
    return g


if __name__ == "__main__":
    main()
