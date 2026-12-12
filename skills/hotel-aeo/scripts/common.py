"""Shared helpers: loading an audit folder, prompts, answer files and their headers. Standard library only."""
import json
import os
import re

PROMPT_ID = re.compile(r"[pb]\d+")
ANSWER_NAME = re.compile(r"(?P<id>[pb]\d+)(?:-s(?P<sample>\d+))?\.(?:md|txt)$")


def load_json(path, default=None):
    if not os.path.exists(path):
        if default is not None:
            return default
        raise SystemExit(f"Missing {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_prompts(path):
    """Read the prompts table. Columns are matched by header name, so extra or reordered columns are fine.
    Returns {id: {"prompt", "cohort", "words", "priority", "lang", "type"}}."""
    prompts = {}
    if not os.path.exists(path):
        return prompts
    header = None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None and cells and cells[0].lower() == "id":
            header = [c.lower() for c in cells]
            continue
        if not cells or not PROMPT_ID.fullmatch(cells[0]):
            continue
        cols = header or ["id", "prompt", "type", "words"]
        row = {cols[i]: cells[i] for i in range(min(len(cols), len(cells)))}
        pid = cells[0]
        cohort = row.get("cohort") or row.get("type") or ""
        if pid.startswith("b"):
            cohort = "branded"
        prompts[pid] = {
            "prompt": row.get("prompt", ""),
            "cohort": cohort,
            "type": cohort,
            "words": row.get("words", ""),
            "priority": (row.get("priority") or "").lower(),
            "lang": row.get("lang") or "en",
        }
    return prompts


def split_header(text):
    """Answer files may start with a '---' header of 'key: value' lines. Returns (meta, body)."""
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            text = text[end + 4:].lstrip("\n")
    return meta, text


def iter_answers(answers_dir):
    """Yield (key, engine, location, prompt_id, sample, path) for every answer file.
    Layouts: <engine>/<location>/<id>-s<n>.md (collected) and <engine>/<id>.md (hand-pasted, one location)."""
    if not os.path.isdir(answers_dir):
        raise SystemExit(f"No answers folder at {answers_dir}")
    for engine in sorted(os.listdir(answers_dir)):
        edir = os.path.join(answers_dir, engine)
        if not os.path.isdir(edir):
            continue
        for entry in sorted(os.listdir(edir)):
            p = os.path.join(edir, entry)
            if os.path.isdir(p):
                for fname in sorted(os.listdir(p)):
                    m = ANSWER_NAME.fullmatch(fname)
                    if m:
                        yield (f"{engine}/{entry}/{os.path.splitext(fname)[0]}", engine, entry, m["id"],
                               int(m["sample"] or 1), os.path.join(p, fname))
            else:
                m = ANSWER_NAME.fullmatch(entry)
                if m:
                    yield (f"{engine}/{os.path.splitext(entry)[0]}", engine, "default", m["id"],
                           int(m["sample"] or 1), p)


def results_name(folder, answers_dir, stem):
    """labels.json / results.json for <folder>/answers, <stem>-<dir>.json for any other answers folder."""
    if os.path.normpath(answers_dir) == os.path.normpath(os.path.join(folder, "answers")):
        return os.path.join(folder, f"{stem}.json")
    return os.path.join(folder, f"{stem}-{os.path.basename(os.path.normpath(answers_dir))}.json")


def competitors(brand):
    """The comp set from brand.json ("competitors" or "comp_set"): {name: {"domain", "aliases"}}."""
    out = {}
    for name, val in (brand.get("competitors") or brand.get("comp_set") or {}).items():
        val = val if isinstance(val, dict) else {"domain": val}
        out[name] = {"domain": val.get("domain", ""), "aliases": val.get("aliases", [])}
    return out
