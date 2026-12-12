"""Claude engine for collect.py: one search-grounded answer per call, through the Anthropic Python SDK.

Needs `pip install anthropic`. Credentials: `ant auth login`, or set ANTHROPIC_API_KEY.
"""
import anthropic

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def ask(prompt, model, location=None, max_tokens=16000, system=""):
    """Return {"text", "sources", "model", "status", "raw"} for one prompt."""
    tool = {"type": "web_search_20260318", "name": "web_search"}
    if location:
        loc = {"type": "approximate"}
        for k in ("city", "region", "country", "timezone"):
            if location.get(k):
                loc[k] = location[k]
        tool["user_location"] = loc
    messages = [{"role": "user", "content": prompt}]
    kwargs = dict(model=model, max_tokens=max_tokens, tools=[tool], messages=messages,
                  betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    if system:
        kwargs["system"] = system

    client = _get_client()
    response = client.beta.messages.create(**kwargs)
    container = getattr(response, "container", None)
    blocks = list(response.content)
    # Server-side search loops can pause; resume by sending the paused turn back unchanged.
    for _ in range(5):
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})
        if container is not None:
            kwargs["container"] = container.id
        response = client.beta.messages.create(**kwargs)
        container = getattr(response, "container", None) or container
        blocks.extend(response.content)

    if response.stop_reason == "refusal":
        return {"status": "refusal", "text": "", "sources": [], "model": response.model, "raw": response.to_dict()}
    if response.stop_reason == "pause_turn":
        return {"status": "error", "error": "turn still paused after 5 resumes", "text": "", "sources": [],
                "model": response.model, "raw": response.to_dict()}

    text, cited, searched = [], [], []
    for b in blocks:
        if b.type == "text":
            text.append(b.text)
            for c in getattr(b, "citations", None) or []:
                url = getattr(c, "url", None)
                if url:
                    cited.append(url)
        elif b.type == "web_search_tool_result" and isinstance(b.content, list):
            searched.extend(r.url for r in b.content if getattr(r, "url", None))
    # Cited URLs first (they back the answer), then the rest of what the search returned.
    sources = list(dict.fromkeys(cited + searched))
    return {"status": "ok" if "".join(text).strip() else "empty", "text": "".join(text).strip(),
            "sources": sources, "cited": list(dict.fromkeys(cited)), "model": response.model,
            "raw": response.to_dict()}
