#!/usr/bin/env python3
"""Collect AI answers for every prompt x engine x guest location x sample.

Usage:
  python3 collect.py AUDIT --dry-run                 # count requests, check keys; sends nothing
  python3 collect.py AUDIT --limit 2                  # smoke test: first 2 prompts only
  python3 collect.py AUDIT --samples 3                # the full run
  python3 collect.py AUDIT --answers AUDIT/answers-2027-02-01 --samples 3   # a rerun

Reads AUDIT/brand.json (locations), AUDIT/engines.json (engines, models, key variable names) and
AUDIT/prompts.md. Writes AUDIT/answers/<engine>/<location>/<id>-s<n>.md, the raw API response next to it
under AUDIT/answers-raw/, and a log of every attempt in AUDIT/collect-log.jsonl. Answers already saved are
skipped, so an interrupted run can be resumed by running it again.

Every call here costs money. Run --dry-run first and get a yes.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, load_prompts  # noqa: E402

PROVIDERS = ("anthropic", "openai", "perplexity", "gemini", "serpapi")
NO_LOCATION = "any"
_log_lock = threading.Lock()


# ---------- HTTP ----------

def http_json(method, url, headers=None, body=None, timeout=240, tries=4):
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"Content-Type": "application/json", "Accept": "application/json", **(headers or {})}
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            detail = e.read(2000).decode("utf-8", "replace")
            last = f"HTTP {e.code}: {detail}"
            if e.code in (408, 409, 429) or e.code >= 500:
                time.sleep(min(60, 4 * 2 ** attempt))
                continue
            raise RuntimeError(last)
        except (urllib.error.URLError, TimeoutError) as e:
            last = f"network: {e}"
            time.sleep(min(60, 4 * 2 ** attempt))
    raise RuntimeError(last)


# ---------- defensive response parsing ----------

def walk(obj):
    stack = [obj]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            yield x
            stack.extend(reversed(list(x.values())))
        elif isinstance(x, list):
            stack.extend(reversed(x))


def extract_text(obj):
    """Text parts from responses shaped like OpenAI/Perplexity/Gemini output arrays:
    any {"type": "output_text"|"text", "text": "..."} object, in order."""
    parts = []
    for d in walk(obj):
        if d.get("type") in ("output_text", "text") and isinstance(d.get("text"), str):
            parts.append(d["text"])
    return "\n".join(p for p in parts if p.strip()).strip()


def extract_urls(obj, keys=("url", "uri", "link")):
    out = []
    for d in walk(obj):
        for k in keys:
            v = d.get(k)
            if isinstance(v, str) and v.startswith(("http://", "https://")):
                out.append(v)
    return list(dict.fromkeys(out))


def cited_urls(obj):
    """URLs from inline citation annotations (url_citation and similar)."""
    out = []
    for d in walk(obj):
        if "citation" in str(d.get("type", "")) and isinstance(d.get("url"), str):
            out.append(d["url"])
    return list(dict.fromkeys(out))


# ---------- engines ----------

def ask_openai(cfg, key, prompt, loc):
    tool = {"type": "web_search"}
    if loc:
        tool["user_location"] = {"type": "approximate",
                                 **{k: loc[k] for k in ("country", "city", "region", "timezone") if loc.get(k)}}
    body = {"model": cfg["model"], "input": prompt, "tools": [tool],
            "include": ["web_search_call.action.sources"]}
    raw = http_json("POST", cfg.get("endpoint", "https://api.openai.com/v1/responses"),
                    {"Authorization": f"Bearer {key}"}, body)
    messages = [o for o in raw.get("output", []) if o.get("type") == "message"]
    cited = cited_urls(messages)
    return {"text": extract_text(messages), "cited": cited,
            "sources": list(dict.fromkeys(cited + extract_urls(raw.get("output", [])))),
            "model": raw.get("model", cfg["model"]), "raw": raw}


def ask_perplexity(cfg, key, prompt, loc):
    tool = {"type": "web_search"}
    if loc:
        ul = {k: loc[k] for k in ("country", "region", "city") if loc.get(k)}
        if loc.get("lat") is not None and loc.get("lon") is not None and ul.get("country"):
            ul.update(latitude=loc["lat"], longitude=loc["lon"])
        tool["user_location"] = ul
    body = {"model": cfg["model"], "input": prompt, "tools": [tool]}
    raw = http_json("POST", cfg.get("endpoint", "https://api.perplexity.ai/v1/agent"),
                    {"Authorization": f"Bearer {key}"}, body)
    output = raw.get("output", raw)
    messages = [o for o in output if isinstance(o, dict) and o.get("type") == "message"] if isinstance(output, list) else output
    cited = cited_urls(messages)
    return {"text": extract_text(messages), "cited": cited,
            "sources": list(dict.fromkeys(cited + extract_urls(output))),
            "model": raw.get("model", cfg["model"]), "raw": raw}


def ask_gemini(cfg, key, prompt, loc):
    body = {"model": cfg["model"], "input": prompt, "tools": [{"type": "google_search"}]}
    headers = {"x-goog-api-key": key}
    if cfg.get("api_revision"):
        headers["Api-Revision"] = cfg["api_revision"]
    raw = http_json("POST", cfg.get("endpoint", "https://generativelanguage.googleapis.com/v1beta/interactions"),
                    headers, body)
    outputs = raw.get("outputs") or raw.get("output") or raw
    # Search suggestion widgets carry HTML, not answer text; drop them before extracting.
    if isinstance(outputs, list):
        outputs = [o for o in outputs if not (isinstance(o, dict) and "search" in str(o.get("type", "")) and "result" in str(o.get("type", "")))]
    cited = cited_urls(outputs)
    return {"text": extract_text(outputs), "cited": cited,
            "sources": list(dict.fromkeys(cited + extract_urls(outputs))),
            "model": raw.get("model", cfg["model"]), "raw": raw}


def serpapi_text(block):
    """Answer text from a SerpApi AI Mode, AI Overview or Bing Copilot block. Uses reconstructed_markdown when
    present; otherwise renders text_blocks: headings, paragraphs, lists (nested), tables, expandable sections."""
    if not isinstance(block, dict):
        return ""
    if isinstance(block.get("reconstructed_markdown"), str) and block["reconstructed_markdown"].strip():
        return block["reconstructed_markdown"].strip()
    lines = []

    def item_text(d):
        title, snippet = (d.get("title") or "").strip(), (d.get("snippet") or "").strip()
        return f"**{title}** {snippet}".strip() if title and snippet and title not in snippet else (title or snippet)

    def render_list(items, depth):
        for it in items or []:
            if isinstance(it, dict):
                t = item_text(it)
                if t:
                    lines.append("  " * depth + "- " + t)
                render_list(it.get("list"), depth + 1)
            elif isinstance(it, str) and it.strip():
                lines.append("  " * depth + "- " + it.strip())

    def render(blocks):
        for b in blocks or []:
            if not isinstance(b, dict):
                continue
            kind, t = b.get("type", ""), item_text(b)
            if t:
                lines.append(("## " if kind == "heading" else "") + t)
            render_list(b.get("list"), 0)
            for row in b.get("table") or []:
                if isinstance(row, list):
                    lines.append("| " + " | ".join(str(c) for c in row) + " |")
            render(b.get("text_blocks"))  # expandable sections

    render(block.get("text_blocks"))
    return "\n".join(lines).strip()


def serpapi_links(block):
    """References first (the answer's sources), then links placed inside the text (snippet_links, list item links)."""
    refs = [r.get("link") for r in (block.get("references") or []) if isinstance(r, dict) and r.get("link")]
    inline = []
    for d in walk(block.get("text_blocks") or []):
        for sl in d.get("snippet_links") or []:
            if isinstance(sl, dict) and str(sl.get("link", "")).startswith("http"):
                inline.append(sl["link"])
        if str(d.get("link", "")).startswith("http") and "reference_indexes" in d:
            inline.append(d["link"])
    return list(dict.fromkeys(refs)), list(dict.fromkeys(inline))


GOOGLE_ENGINES = ("google_ai_mode", "google")


def ask_serpapi(cfg, key, prompt, loc):
    """google_ai_mode (AI Mode tab), google (the AI Overview above normal results), bing_copilot (Copilot)."""
    engine = cfg.get("engine", "google_ai_mode")
    params = {"engine": engine, "q": prompt, "api_key": key}
    if loc:
        if loc.get("serpapi_location"):
            params["location"] = loc["serpapi_location"]
        elif engine == "bing_copilot" and loc.get("lat") is not None and loc.get("lon") is not None:
            params["lat"], params["lon"] = loc["lat"], loc["lon"]
        if engine in GOOGLE_ENGINES and loc.get("country"):
            params["gl"] = loc["country"].lower()
    if engine in GOOGLE_ENGINES:
        # AI Overviews are shown mostly for English searches; keep hl explicit and the same across runs.
        params["hl"] = cfg.get("hl", "en")
    base = cfg.get("endpoint", "https://serpapi.com/search.json")
    raw = http_json("GET", base + "?" + urllib.parse.urlencode(params), {})
    if engine == "google":
        block = raw.get("ai_overview")
        if not block:
            # Google showed no AI Overview for this query: a result in itself, logged as no_answer.
            return {"status": "no_answer", "text": "", "sources": [], "model": "google-ai-overview",
                    "raw": {"no_ai_overview": True, "search_parameters": raw.get("search_parameters")}}
        if block.get("page_token") and not block.get("text_blocks"):
            # Google loads some overviews separately; the token expires about a minute after the search.
            more = http_json("GET", base + "?" + urllib.parse.urlencode(
                {"engine": "google_ai_overview", "page_token": block["page_token"], "api_key": key}), {})
            block = more.get("ai_overview") or more
            raw = {"search": raw, "ai_overview_request": more}
    else:
        block = raw
    if isinstance(block, dict) and block.get("error") and not block.get("text_blocks"):
        return {"status": "error", "error": str(block["error"]), "text": "", "sources": [], "model": engine, "raw": raw}
    refs, inline = serpapi_links(block)
    return {"text": serpapi_text(block), "cited": inline or refs, "sources": list(dict.fromkeys(refs + inline)),
            "model": {"google": "google-ai-overview"}.get(engine, engine),
            "raw": {k: v for k, v in raw.items() if k != "search_metadata"} if isinstance(raw, dict) else raw}


def ask(engine_id, cfg, prompt, loc, settings):
    provider = cfg["provider"]
    if provider == "anthropic":
        import claude_engine  # needs the anthropic package; imported only when used
        return claude_engine.ask(prompt, cfg["model"], loc, settings.get("max_tokens", 16000),
                                 settings.get("system_prompt", ""))
    key = os.environ.get(cfg["key_env"], "")
    return {"openai": ask_openai, "perplexity": ask_perplexity, "gemini": ask_gemini,
            "serpapi": ask_serpapi}[provider](cfg, key, prompt, loc)


# ---------- answer files ----------

ERROR_MARKERS = ("something went wrong", "an error occurred", "i'm unable to access", "rate limit")


def classify(result):
    status = result.get("status")
    if status and status != "ok":
        return status
    text = (result.get("text") or "").strip()
    if not text:
        return "empty"
    if len(text) < 200 and any(m in text.lower() for m in ERROR_MARKERS):
        return "error_text"
    return "ok"


def write_answer(path, meta, result):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = "---\n" + "".join(f"{k}: {v}\n" for k, v in meta.items()) + "---\n\n"
    body = result["text"].strip() + "\n"
    if result.get("sources"):
        body += "\n## Sources\n\n" + "".join(f"{i}. {u}\n" for i, u in enumerate(result["sources"], 1))
    if result.get("cited"):
        body += "\n## Cited inline\n\n" + "".join(f"- {u}\n" for u in result["cited"])
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(head + body)
    os.replace(tmp, path)


def log_path(folder, answers_dir):
    """collect-log.jsonl for FOLDER/answers, collect-log-<answers folder>.jsonl for any other answers folder."""
    if os.path.normpath(answers_dir) == os.path.normpath(os.path.join(folder, "answers")):
        return os.path.join(folder, "collect-log.jsonl")
    return os.path.join(folder, f"collect-log-{os.path.basename(os.path.normpath(answers_dir))}.jsonl")


def log(path, entry):
    with _log_lock, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def logged_no_answer(path):
    """Keys previously logged as 'no_answer' (e.g. Google showed no AI Overview): don't pay for them again."""
    done = set()
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("status") == "no_answer":
                done.add(e["key"])
    return done


# ---------- main ----------

def build_jobs(engines, locations, prompts, args):
    ids = sorted(prompts)
    if args.limit:
        disc = [i for i in ids if i.startswith("p")][:args.limit]
        ids = disc + [i for i in ids if i.startswith("b")][:1]
    if args.prompts:
        wanted = set(args.prompts.split(","))
        ids = [i for i in ids if i in wanted]
    jobs = []
    for eid, cfg in engines.items():
        locs = [l for l in locations if not args.locations or l["id"] in args.locations.split(",")]
        if not cfg.get("locations", True):
            locs = [{"id": NO_LOCATION}]
        for loc in locs:
            for pid in ids:
                p = prompts[pid]
                n = args.samples if p["priority"] == "high" else args.samples_other
                for s in range(1, n + 1):
                    jobs.append((eid, cfg, loc, pid, p, s))
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--answers", help="answers folder (default FOLDER/answers)")
    ap.add_argument("--engines", help="comma-separated engine ids (default: all enabled in engines.json)")
    ap.add_argument("--locations", help="comma-separated location ids (default: all in brand.json)")
    ap.add_argument("--prompts", help="comma-separated prompt ids")
    ap.add_argument("--samples", type=int, default=3, help="samples per high-priority prompt (default 3)")
    ap.add_argument("--samples-other", type=int, default=1, help="samples per other prompt (default 1)")
    ap.add_argument("--limit", type=int, help="only the first N discovery prompts and one branded prompt")
    ap.add_argument("--concurrency", type=int)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    folder = args.folder
    answers_dir = args.answers or os.path.join(folder, "answers")
    raw_dir = answers_dir.rstrip("/") + "-raw"
    brand = load_json(os.path.join(folder, "brand.json"))
    settings = load_json(os.path.join(folder, "engines.json"))
    prompts = load_prompts(os.path.join(folder, "prompts.md"))
    if not prompts:
        sys.exit(f"No prompts found in {folder}/prompts.md")
    engines = {k: v for k, v in settings.get("engines", {}).items() if v.get("enabled", True)}
    if args.engines:
        engines = {k: v for k, v in engines.items() if k in args.engines.split(",")}
    bad = [k for k, v in engines.items() if v.get("provider") not in PROVIDERS]
    if bad:
        sys.exit(f"Unknown provider for {bad}; use one of {PROVIDERS}")
    locations = brand.get("locations") or []
    if not locations:
        sys.exit("brand.json has no locations; add at least one (see references/inputs.md)")

    jobs = build_jobs(engines, locations, prompts, args)
    logfile = log_path(folder, answers_dir)
    skip_logged = logged_no_answer(logfile)

    def path_for(eid, loc, pid, s):
        return os.path.join(answers_dir, eid, loc["id"], f"{pid}-s{s}.md")

    todo = [j for j in jobs if not os.path.exists(path_for(j[0], j[2], j[3], j[5]))
            and f"{j[0]}/{j[2]['id']}/{j[3]}-s{j[5]}" not in skip_logged]

    print(f"{len(jobs)} answers planned, {len(jobs) - len(todo)} already saved, {len(todo)} to collect.")
    counts = {}
    for eid, _, loc, *_ in todo:
        counts.setdefault(eid, {}).setdefault(loc["id"], 0)
        counts[eid][loc["id"]] += 1
    for eid, per in counts.items():
        cfg = engines[eid]
        print(f"  {eid:<20} {cfg.get('model', cfg.get('engine', '')):<22} " +
              ", ".join(f"{l}: {n}" for l, n in per.items()))
    missing = []
    for eid, cfg in engines.items():
        if cfg["provider"] == "anthropic":
            try:
                import anthropic  # noqa: F401
            except ImportError:
                missing.append(f"{eid}: pip install anthropic")
            if not (os.environ.get(cfg.get("key_env", "ANTHROPIC_API_KEY")) or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
                print(f"  note: {eid}: no {cfg.get('key_env')} set; fine if `ant auth login` has been run")
        elif not os.environ.get(cfg["key_env"]):
            missing.append(f"{eid}: set {cfg['key_env']}")
        if not cfg.get("locations", True):
            print(f"  note: {eid} has no location control; its answers are saved under location '{NO_LOCATION}'")
    if missing:
        print("Missing before a real run:\n  " + "\n  ".join(missing))
    if args.dry_run:
        print("Dry run: nothing sent.")
        return 0
    if missing:
        sys.exit("Fix the missing items above, or leave those engines out with --engines.")

    today = datetime.date.today().isoformat()
    done = {"ok": 0, "failed": 0}

    def run(job):
        eid, cfg, loc, pid, p, s = job
        key = f"{eid}/{loc['id']}/{pid}-s{s}"
        loc_arg = None if loc["id"] == NO_LOCATION else loc
        try:
            result = ask(eid, cfg, p["prompt"], loc_arg, settings)
        except Exception as e:  # one failure shouldn't stop the run
            log(logfile, {"key": key, "status": "error", "error": str(e)[:1000], "at": today})
            return key, "error"
        status = classify(result)
        raw_path = os.path.join(raw_dir, eid, loc["id"], f"{pid}-s{s}.json")
        os.makedirs(os.path.dirname(raw_path), exist_ok=True)
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(result.get("raw", {}), f, default=str)
        if status == "ok":
            meta = {"engine": eid, "surface": "api", "provider": cfg["provider"],
                    "model": result.get("model", ""), "location": loc["id"], "sample": s, "prompt_id": pid,
                    "prompt": p["prompt"].replace("\n", " "), "collected_at": today}
            write_answer(path_for(eid, loc, pid, s), meta, result)
        log(logfile, {"key": key, "status": status, "at": today, "sources": len(result.get("sources", [])),
                      **({"error": result["error"][:500]} if result.get("error") else {})})
        return key, status

    workers = args.concurrency or settings.get("concurrency", 4)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (key, status) in enumerate(pool.map(run, todo), 1):
            done["ok" if status == "ok" else "failed"] += 1
            if status != "ok":
                print(f"  {key}: {status}")
            if i % 25 == 0:
                print(f"  {i}/{len(todo)} done")
    print(f"Saved {done['ok']} answers. {done['failed']} not saved (see {logfile}). "
          "Run again to retry them.")
    print("Before scoring, open a few answers per engine and check the text is complete and Sources are listed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
