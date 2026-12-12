"""Fixture checks for the scripts. Sends nothing to any API. Run: python3 -I tests/test_scripts.py"""
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
AUDIT = os.path.join(HERE, "fixture", "audit")
sys.path.insert(0, SCRIPTS)
import site_check as sc  # noqa: E402


def run(*args, check=True):
    return subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True, check=check)


def copy_audit():
    tmp = tempfile.mkdtemp()
    dst = os.path.join(tmp, "audit")
    shutil.copytree(AUDIT, dst)
    return dst


# ---------------- site_check ----------------
urls = ["https://h.example/terms", "https://h.example/privacy", "https://h.example/careers", "https://h.example/gift-cards",
        "https://h.example/rooms/king", "https://h.example/offers/winter", "https://h.example/dining",
        "https://h.example/weddings", "https://h.example/faq", "https://h.example/journal/post-1",
        "https://h.example/pets"]
order = sc.crawl_order(urls)
assert all(order.index(k) < 6 for k in ["https://h.example/rooms/king", "https://h.example/dining",
                                        "https://h.example/faq", "https://h.example/pets"]), order
assert set(order[-4:]) == {"https://h.example/terms", "https://h.example/privacy", "https://h.example/careers",
                           "https://h.example/gift-cards"}, order

robots = "User-agent: *\nDisallow: /rooms\n\nUser-agent: GPTBot\nDisallow: /\n"
b = sc.check_robots(sc.robots_rules(robots), ["/", "/rooms/", "/faq/"])
assert b["OAI-SearchBot"] == ["/rooms/"] and b["GPTBot"] == ["/", "/rooms/", "/faq/"]
probs = sc.robots_problems("The site's", b)
assert any("Google-Extended" in p for p in probs) and not any(p.startswith("The site's robots.txt blocks GPTBot") for p in probs)
assert sc.related_hosts("www.h.example", ["https://book.h.example/x", "https://blog.h.example/", "https://app.h.example/",
                                          "https://book.other.example/"]) == ["blog.h.example", "book.h.example"]

html = open(os.path.join(HERE, "fixture", "site", "rooms", "index.html"), encoding="utf-8").read()
ls = sc.lodging_schema(html)
assert ls["types"] == ["Hotel"] and "checkinTime" in ls["present"] and "geo" in ls["missing"], ls
bk = sc.booking_links(html, "https://h.example/rooms", "h.example")
assert set(bk["vendors"]) == {"SynXis (Sabre)", "Cloudbeds"}, bk["vendors"]
assert len(bk["iframes"]) == 1 and len(bk["dated_links"]) == 1, bk
text = sc.parse_html(html)[0]
found = {t: bool(re.search(rx, text, re.I)) for t, rx in sc.POLICY_TOPICS.items()}
assert found["pets"] and found["parking"] and found["check-in time"] and found["cancellation"] and not found["accessibility"], found

os.chdir(os.path.join(HERE, "fixture", "site"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
rows, problems, _ = sc.crawl([base + "/rooms/"], 1)
assert rows[0]["canonical"] == "/rooms" and not problems, problems
srv.shutdown()
print("site_check checks passed")

# ---------------- score_answers ----------------
a = copy_audit()
res = run(os.path.join(SCRIPTS, "score_answers.py"), a)
d = json.load(open(os.path.join(a, "results.json")))
s = d["summary"]
o = s["overall"]
assert s["discovery_answers"] == 5 and s["labelled"] == "4/5", s
assert o["named"] == "3/5" and o["own_site_cited"] == "1/5", o
assert o["recommended"] == "2/4" and o["first"] == "1/4", o
assert o["direct_link"] == "1/2" and o["ota_only_link"] == "1/2", o
assert s["share_of_voice"]["The Marlow"].startswith("28.6%"), s["share_of_voice"]
assert s["recommended_names_matching_no_tracked_hotel"] == {"Riverbend Inn": 1}
assert s["vacancy"] == "1/4" and s["vacant_prompts"] == ["p002"]
assert s["consistency"] == {"p001 | chatgpt-api | nyc": "2/2"} and s["consistency_summary"]["every_sample"] == 1
assert set(s["by_location"]) == {"nyc", "lon", "default"} and s["by_surface"]["app"]["answers"] == 1
assert s["by_engine_location"]["chatgpt-api @ nyc"]["recommended"] == "2/3"
rows = {r["key"]: r for r in d["answers"]}
assert rows["chatgpt-api/nyc/p001-s1"]["named_in_order"] == ["The Marlow", "Foundry House"]  # not "Marlow House Inn"
assert rows["chatgpt-api/nyc/p001-s2"]["url_channels"] == {"ota": 1}
assert rows["chatgpt-api/nyc/p001-s2"]["named_in_order"][:2] == ["Foundry House", "The Larkspur"]
assert ["visit-hudson.example", 1, "tourism"] in s["top_cited_domains"]
assert s["link_channels_all_answers"]["maps"] == 1 and s["branded_answers"] == 1
assert "Saved" in res.stdout
print("score_answers checks passed")

# ---------------- collect ----------------
import collect  # noqa: E402

calls = []


def fake_http(method, url, headers=None, body=None, **kw):
    calls.append((method, url, body))
    if "openai" in url:
        return {"model": "m1", "output": [
            {"type": "web_search_call", "action": {"type": "search", "query": "q", "sources": [{"type": "url", "url": "https://a.example/1"}]}},
            {"type": "message", "content": [{"type": "output_text", "text": "Stay at The Marlow.",
                                             "annotations": [{"type": "url_citation", "url": "https://b.example/2"}]}]}]}
    if "perplexity" in url:
        return {"model": "pplx", "output": [
            {"type": "search_results", "queries": ["q"], "results": [{"id": 1, "url": "https://c.example", "snippet": "s"}]},
            {"type": "message", "content": [{"type": "output_text", "text": "Answer [1]", "annotations": []}]}]}
    if "googleapis" in url:
        return {"model": "g", "outputs": [
            {"type": "google_search_call", "queries": ["q"]},
            {"type": "google_search_result", "search_suggestions": "<div>chips</div>", "text": "not answer"},
            {"type": "text", "text": "Gemini says Y", "annotations": [{"type": "url_citation", "url": "https://d.example"}]}]}
    if "engine=google_ai_mode" in url:
        return {"reconstructed_markdown": "AI mode answer", "references": [{"link": "https://e.example", "title": "e"}]}
    if "engine=google&" in url:
        return {"organic_results": []}
    raise AssertionError(url)


collect.http_json = fake_http
loc = {"id": "nyc", "city": "New York", "region": "New York", "country": "US", "timezone": "America/New_York",
       "lat": 40.7, "lon": -74.0, "serpapi_location": "New York,New York,United States"}
r = collect.ask_openai({"model": "m"}, "k", "q", loc)
assert r["text"] == "Stay at The Marlow." and r["cited"] == ["https://b.example/2"] and r["sources"] == ["https://b.example/2", "https://a.example/1"], r
assert calls[-1][2]["tools"][0]["user_location"]["city"] == "New York"
r = collect.ask_perplexity({"model": "perplexity/sonar"}, "k", "q", loc)
assert r["text"] == "Answer [1]" and r["sources"] == ["https://c.example"], r
assert calls[-1][2]["tools"][0]["user_location"]["latitude"] == 40.7
r = collect.ask_gemini({"model": "g", "api_revision": "2026-05-20"}, "k", "q", None)
assert r["text"] == "Gemini says Y" and r["sources"] == ["https://d.example"], r
r = collect.ask_serpapi({"engine": "google_ai_mode"}, "k", "q", loc)
assert r["text"] == "AI mode answer" and r["sources"] == ["https://e.example"] and "gl=us" in calls[-1][1]
r = collect.ask_serpapi({"engine": "google"}, "k", "q", loc)
assert r["status"] == "no_answer"
assert collect.classify({"text": "Sorry, something went wrong."}) == "error_text"
assert collect.classify({"text": "x" * 300}) == "ok" and collect.classify({"text": " "}) == "empty"

a = copy_audit()
res = run(os.path.join(SCRIPTS, "collect.py"), a, "--dry-run")
assert "15 answers planned, 5 already saved, 10 to collect." in res.stdout, res.stdout
assert "Skipped (the rest still run)" in res.stdout and "HOTEL_AEO_TEST_NO_SUCH_KEY is not set" in res.stdout
assert "Dry run: nothing sent." in res.stdout and not os.path.exists(os.path.join(a, "engines-skipped.json"))
assert "gemini-api has no location control" in res.stdout
res = run(os.path.join(SCRIPTS, "collect.py"), a, "--dry-run", "--samples", "5", "--locations", "nyc", "--engines", "chatgpt-api")
assert "7 answers planned" in res.stdout, res.stdout

# A real run with the fake transport writes answers in the scorer's layout.
sys.argv = ["collect.py", a, "--engines", "chatgpt-api", "--locations", "lon", "--concurrency", "1"]
os.environ["HOTEL_AEO_TEST_NO_SUCH_KEY"] = "test"
assert collect.main() == 0
saved = open(os.path.join(a, "answers", "chatgpt-api", "lon", "p001-s2.md")).read()
assert "location: lon" in saved and "## Sources" in saved and "https://b.example/2" in saved
del os.environ["HOTEL_AEO_TEST_NO_SUCH_KEY"]
print("collect checks passed")

# ---------------- claude_engine (fake SDK client) ----------------
sys.modules.setdefault("anthropic", types.ModuleType("anthropic"))
import claude_engine  # noqa: E402

NS = types.SimpleNamespace


class FakeResp(NS):
    def to_dict(self):
        return {"stop_reason": self.stop_reason}


responses = [
    FakeResp(stop_reason="pause_turn", model="claude-x", container=None, content=[
        NS(type="server_tool_use"),
        NS(type="web_search_tool_result", content=[NS(url="https://s1.example"), NS(url="https://s2.example")])]),
    FakeResp(stop_reason="end_turn", model="claude-x", container=None, content=[
        NS(type="text", text="Stay at The Marlow.", citations=[NS(url="https://s2.example")])]),
]
sent = []


class FakeMessages:
    def create(self, **kw):
        sent.append(kw)
        return responses[len(sent) - 1]


claude_engine._client = NS(beta=NS(messages=FakeMessages()))
r = claude_engine.ask("q", "claude-opus-5-5", loc)
assert r["status"] == "ok" and r["text"] == "Stay at The Marlow.", r
assert r["sources"] == ["https://s2.example", "https://s1.example"] and len(sent) == 2
assert sent[0]["tools"][0]["user_location"] == {"type": "approximate", "city": "New York", "region": "New York",
                                                "country": "US", "timezone": "America/New_York"}
assert sent[1]["messages"][-1]["role"] == "assistant"
print("claude_engine checks passed")

# ---------------- label_answers, paste_pack ----------------
a = copy_audit()
res = run(os.path.join(SCRIPTS, "label_answers.py"), a, "--dry-run")
assert "6 answers, 4 already labelled, 2 to label" in res.stdout, res.stdout
res = run(os.path.join(SCRIPTS, "label_answers.py"), a, "--audit-sample", "2")
assert os.path.exists(os.path.join(a, "label-audit.md"))
import label_answers  # noqa: E402
system = label_answers.build_system(json.load(open(os.path.join(a, "brand.json"))))
assert "Foundry House, The Larkspur" in system and "Marlow House Inn" in system and "be.synxis.com" in system
res = run(os.path.join(SCRIPTS, "paste_pack.py"), a)
pack = open(os.path.join(a, "paste-pack-nyc.md")).read()
assert "p001" in pack and "b01" in pack and "p002" not in pack and "answers/<app>/nyc/p001.md" in pack
print("label_answers and paste_pack checks passed")
# ---------------- google_hotels ----------------
import google_hotels as gh  # noqa: E402

d = gh.decode_link("https://www.google.com/travel/lodging/clk?pc=x&pcurl=https://linkcenterus.derbysoftca.com/dplatform-linkcenter/booking.htm?hotelCode%3DHILTON-DPSBA%26x%3D1&ap=1")
assert d["kind"] == "lodging" and d["host"] == "linkcenterus.derbysoftca.com" and gh.vendor_for(d["host"], []) == "DerbySoft", d
assert gh.decode_link("https://www.google.com/aclk?sa=l&ai=abc&adurl")["kind"] == "ad"
assert [(b - a).days for a, b in gh.default_dates(gh.datetime.date(2026, 12, 11))] == [2, 1, 2]


def lodging(dest):
    return "https://www.google.com/travel/lodging/clk?pc=1&pcurl=" + gh.urllib.parse.quote(dest, safe="")


def gh_fake(method, url, headers=None, body=None, **kw):
    q = dict(gh.urllib.parse.parse_qsl(gh.urllib.parse.urlparse(url).query))
    assert q["engine"] == "google_hotels" and q["gl"] == "us"
    if q.get("property_token") == "TOK_M":
        day = q["check_in_date"]
        if day == "2027-03-12":
            return {"name": "The Marlow Hotel", "check_in_time": "3:00 PM", "link": "https://themarlow.example/",
                    "featured_prices": [{"source": "The Marlow", "official": True, "link": "https://www.google.com/aclk?sa=l&adurl",
                                         "total_rate": {"extracted_lowest": 300}}],
                    "prices": [{"source": "The Marlow", "official": True, "link": lodging("https://be.synxis.com/?hotel=1&arrive=2027-03-12"),
                                "total_rate": {"extracted_lowest": 300}},
                               {"source": "Booking.com", "link": "https://www.google.com/travel/lodging/clk?pcurl=https%3A%2F%2Fbooking.com%2Fx",
                                "total_rate": {"extracted_lowest": 280}}]}
        if day == "2027-03-16":
            return {"name": "The Marlow Hotel", "prices": [{"source": "Expedia.com", "total_rate": {"extracted_lowest": 150}}]}
        return {"name": "The Marlow Hotel", "prices": [
            {"source": "The Marlow", "official": True, "link": lodging("https://be.synxis.com/?hotel=1"), "total_rate": {"extracted_lowest": 250}},
            {"source": "Expedia.com", "total_rate": {"extracted_lowest": 260}}]}
    if q.get("q", "").startswith("The Marlow"):
        return {"properties": [{"name": "The Marlow Hotel", "property_token": "TOK_M"}, {"name": "Riverside Motel", "property_token": "Z"}]}
    if q.get("q", "").startswith("Foundry House") or q.get("property_token") == "TOK_F":
        # No "official" key: falls back to matching the source name.
        return {"name": "Foundry House", "property_token": "TOK_F",
                "prices": [{"source": "Foundry House", "total_rate": {"extracted_lowest": 200}},
                           {"source": "Booking.com", "total_rate": {"extracted_lowest": 210}}]}
    if q.get("q", "").startswith("The Larkspur"):
        return {"properties": []}
    raise AssertionError(url)


a = copy_audit()
res = run(os.path.join(SCRIPTS, "google_hotels.py"), a, "--dry-run", "--dates", "2027-03-12:2027-03-14,2027-03-16:2027-03-17,2027-05-07:2027-05-09")
assert "3 hotels x 3 date pairs: about 12 SerpApi searches" in res.stdout, res.stdout
collect.http_json = gh_fake
gh.collect.http_json = gh_fake
os.environ["SERPAPI_API_KEY"] = "test"
sys.argv = ["google_hotels.py", a, "--dates", "2027-03-12:2027-03-14,2027-03-16:2027-03-17,2027-05-07:2027-05-09"]
assert gh.main() == 0
del os.environ["SERPAPI_API_KEY"]
g = json.load(open(os.path.join(a, "google-hotels.json")))
m = g["summary"]["The Marlow"]
assert m["official_dates"] == "2/3" and m["official_featured_dates"] == 1 and m["official_dearer_dates"] == "1/2", m
assert m["destinations"] == ["be.synxis.com (hotel's own site or booking engine)"], m
r1 = g["hotels"]["The Marlow"]["dates"]["2027-03-12:2027-03-14"]
assert r1["price_gap"]["difference"] == 20 and r1["price_gap"]["cheapest_other_source"] == "Booking.com"
assert set(r1["official_link_kinds"]) == {"ad", "lodging"}
assert g["hotels"]["The Marlow"]["facts"]["check_in_time"] == "3:00 PM"
assert g["summary"]["Foundry House"]["official_dates"] == "3/3"
assert g["hotels"]["Foundry House"]["dates"]["2027-03-12:2027-03-14"]["official_detected_by"] == ["name"]
assert "not found" in g["hotels"]["The Larkspur"]["error"]
assert any("appears on 2 of 3 date pairs" in p for p in g["problems"]), g["problems"]
assert any("1 of 1 comp-set hotels" in p for p in g["problems"]), g["problems"]
assert json.load(open(os.path.join(a, "google-hotels-tokens.json"))) == {"The Marlow": "TOK_M", "Foundry House": "TOK_F"}
print("google_hotels checks passed")
# ---------------- SerpApi engines: AI Mode, AI Overview, Copilot ----------------
serp_calls = []


def serp_fake(method, url, headers=None, body=None, **kw):
    q = dict(collect.urllib.parse.parse_qsl(collect.urllib.parse.urlparse(url).query))
    serp_calls.append(q)
    eng = q["engine"]
    if eng == "google" and q["q"] == "needs token":
        return {"ai_overview": {"page_token": "TOK", "serpapi_link": "x"}}
    if eng == "google_ai_overview":
        assert q["page_token"] == "TOK"
        return {"ai_overview": {"text_blocks": [{"type": "paragraph", "snippet": "Loaded later."}],
                                "references": [{"link": "https://late.example"}]}}
    if eng == "google" and q["q"] == "broken":
        return {"ai_overview": {"error": "Can't generate an AI overview right now. Try again later."}}
    if eng == "google":
        return {"ai_overview": {"text_blocks": [
            {"type": "heading", "snippet": "Dog-friendly hotels in Hudson"},
            {"type": "paragraph", "snippet": "A few options:", "snippet_links": [{"text": "The Marlow", "link": "https://themarlow.example/pets"}]},
            {"type": "list", "list": [
                {"title": "The Marlow:", "snippet": "dogs stay for $40.", "reference_indexes": [0],
                 "list": [{"snippet": "Two dogs per room."}]},
                {"title": "Foundry House:", "snippet": "dogs welcome.", "reference_indexes": [1]}]},
            {"type": "table", "table": [["Hotel", "Pet fee"], ["The Marlow", "$40"]]},
            {"type": "expandable", "text_blocks": [{"type": "paragraph", "snippet": "Parking is limited downtown."}]}],
            "references": [{"index": 0, "link": "https://www.tripadvisor.com/x"}, {"index": 1, "link": "https://foundryhouse.example/"}]}}
    if eng == "bing_copilot":
        return {"text_blocks": [{"type": "paragraph", "snippet": "Try The Marlow in Hudson.", "reference_indexes": [0]}],
                "references": [{"index": 0, "title": "t", "link": "https://www.booking.com/hotel/us/the-marlow.html", "source": "booking.com"}]}
    raise AssertionError(url)


collect.http_json = serp_fake
r = collect.ask_serpapi({"engine": "google"}, "k", "dog friendly hotel hudson", loc)
assert "## Dog-friendly hotels in Hudson" in r["text"] and "- **The Marlow:** dogs stay for $40." in r["text"], r["text"]
assert "  - Two dogs per room." in r["text"] and "| The Marlow | $40 |" in r["text"] and "Parking is limited" in r["text"]
assert r["sources"] == ["https://www.tripadvisor.com/x", "https://foundryhouse.example/", "https://themarlow.example/pets"], r["sources"]
assert serp_calls[-1]["hl"] == "en" and serp_calls[-1]["gl"] == "us" and serp_calls[-1]["location"].startswith("New York")
r = collect.ask_serpapi({"engine": "google"}, "k", "needs token", loc)
assert r["text"] == "Loaded later." and r["sources"] == ["https://late.example"] and serp_calls[-1]["engine"] == "google_ai_overview"
r = collect.ask_serpapi({"engine": "google"}, "k", "broken", loc)
assert r["status"] == "error" and collect.classify(r) == "error"
r = collect.ask_serpapi({"engine": "bing_copilot"}, "k", "q", loc)
assert r["text"] == "Try The Marlow in Hudson." and r["sources"] == ["https://www.booking.com/hotel/us/the-marlow.html"]
assert serp_calls[-1]["location"].startswith("New York") and "gl" not in serp_calls[-1] and "hl" not in serp_calls[-1]
r = collect.ask_serpapi({"engine": "bing_copilot"}, "k", "q", dict(loc, serpapi_location=""))
assert serp_calls[-1]["lat"] == "40.7" and serp_calls[-1]["lon"] == "-74.0" and "location" not in serp_calls[-1]
assert r["model"] == "bing_copilot"

# AI Overview presence, from the collect log, shows up in the scores.
a = copy_audit()
with open(collect.log_path(a, os.path.join(a, "answers")), "w") as f:
    for k, st in [("google-aioverview/nyc/p001-s1", "no_answer"), ("google-aioverview/nyc/p002-s1", "ok"),
                  ("google-aioverview/nyc/b01-s1", "no_answer"), ("google-aimode/nyc/p001-s1", "ok")]:
        f.write(json.dumps({"key": k, "status": st}) + "\n")
assert collect.log_path(a, os.path.join(a, "answers-2027")) .endswith("collect-log-answers-2027.jsonl")
run(os.path.join(SCRIPTS, "score_answers.py"), a)
s2 = json.load(open(os.path.join(a, "results.json")))["summary"]
assert s2["answer_shown_by_engine_location"] == {"google-aioverview @ nyc": "1/2"}, s2.get("answer_shown_by_engine_location")
print("serpapi engine checks passed")
# ---------------- missing and rejected keys: skip the engine, record it, keep going ----------------
assert collect.key_problem(collect.HTTPStatusError(401, "bad key")).startswith("key rejected")
assert "403" in collect.key_problem(collect.HTTPStatusError(403, "no access"))
assert "credit" in collect.key_problem(collect.HTTPStatusError(429, '{"error":{"code":"insufficient_quota"}}'))
assert collect.key_problem(collect.HTTPStatusError(500, "oops")) is None and collect.key_problem(ValueError("x")) is None
try:
    collect.serpapi_account_error({"error": "Invalid API key. Your API key should be here: https://serpapi.com/manage-api-key"})
    raise AssertionError("expected KeyProblem")
except collect.KeyProblem:
    pass

a = copy_audit()
json.dump({"engines": {
    "chatgpt-api": {"enabled": True, "provider": "openai", "model": "m", "key_env": "HOTEL_AEO_TEST_GOOD", "locations": True},
    "gemini-api": {"enabled": True, "provider": "gemini", "model": "g", "key_env": "HOTEL_AEO_TEST_UNSET", "locations": False},
    "google-aimode": {"enabled": True, "provider": "serpapi", "engine": "google_ai_mode", "key_env": "HOTEL_AEO_TEST_SERP", "locations": True},
    "copilot-api": {"enabled": True, "provider": "serpapi", "engine": "bing_copilot", "key_env": "HOTEL_AEO_TEST_SERP", "locations": True},
}}, open(os.path.join(a, "engines.json"), "w"))
calls = {"serp": 0}


def key_fake(method, url, headers=None, body=None, **kw):
    if "serpapi" in url:
        calls["serp"] += 1
        raise collect.HTTPStatusError(401, '{"error":"Invalid API key."}')
    return {"output": [{"type": "message", "content": [{"type": "output_text", "text": "The Marlow is lovely. " * 20,
                                                          "annotations": [{"type": "url_citation", "url": "https://a.example/"}]}]}]}


collect.http_json = key_fake
os.environ.update(HOTEL_AEO_TEST_GOOD="k", HOTEL_AEO_TEST_SERP="bad")
os.environ.pop("HOTEL_AEO_TEST_UNSET", None)
sys.argv = ["collect.py", a, "--locations", "lon", "--concurrency", "1"]
assert collect.main() == 0
for k in ("HOTEL_AEO_TEST_GOOD", "HOTEL_AEO_TEST_SERP"):
    del os.environ[k]
sk = json.load(open(os.path.join(a, "engines-skipped.json")))
assert set(sk) == {"gemini-api", "google-aimode", "copilot-api"}, sk
assert sk["gemini-api"]["reason"] == "HOTEL_AEO_TEST_UNSET is not set"
assert sk["google-aimode"]["reason"].startswith("key rejected") or sk["copilot-api"]["reason"].startswith("key rejected")
assert any("same key as" in v["reason"] for v in sk.values()), sk
assert calls["serp"] == 1, calls  # the rejected key is tried once, not once per answer
assert os.path.exists(os.path.join(a, "answers", "chatgpt-api", "lon", "p001-s3.md"))
run(os.path.join(SCRIPTS, "score_answers.py"), a)
s3 = json.load(open(os.path.join(a, "results.json")))["summary"]
assert set(s3["engines_skipped"]) == {"gemini-api", "google-aimode", "copilot-api"}

# Google Hotels without a key: recorded as skipped, not as "no official option".
os.environ.pop("SERPAPI_API_KEY", None)
sys.argv = ["google_hotels.py", a, "--dates", "2027-03-12:2027-03-14"]
assert gh.main() == 0
assert json.load(open(os.path.join(a, "google-hotels.json")))["skipped"] == "SERPAPI_API_KEY is not set"
# ...and with a rejected key it stops at the first call.
gh.collect.http_json = lambda *a_, **k_: {"error": "Invalid API key. Your API key should be here: x"}
os.environ["SERPAPI_API_KEY"] = "bad"
assert gh.main() == 0
del os.environ["SERPAPI_API_KEY"]
assert "rejected" in json.load(open(os.path.join(a, "google-hotels.json")))["skipped"]
run(os.path.join(SCRIPTS, "score_answers.py"), a)
assert "rejected" in json.load(open(os.path.join(a, "results.json")))["summary"]["google_hotels_skipped"]
print("key skip checks passed")
print("all checks passed")
