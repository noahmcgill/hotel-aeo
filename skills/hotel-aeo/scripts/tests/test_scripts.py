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
assert "Missing before a real run" in res.stdout and "Dry run: nothing sent." in res.stdout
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
print("all checks passed")
