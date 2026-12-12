#!/usr/bin/env python3
"""Write paste packs for collecting answers by hand in the consumer apps.

Usage: python3 paste_pack.py AUDIT [--all] [--locations nyc,lon]
Writes AUDIT/paste-pack-<location>.md: the high-priority prompts (or all with --all), numbered, with the
file name each answer should be saved as for every app engine listed in engines.json "app_engines".
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, load_prompts  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--all", action="store_true", help="every prompt, not only priority: high")
    ap.add_argument("--locations", help="comma-separated location ids (default: the first location only)")
    args = ap.parse_args()

    brand = load_json(os.path.join(args.folder, "brand.json"))
    settings = load_json(os.path.join(args.folder, "engines.json"), {})
    apps = settings.get("app_engines") or ["chatgpt-app", "claude-app", "gemini-app", "perplexity-app",
                                           "google-aimode-app", "copilot-app"]
    prompts = load_prompts(os.path.join(args.folder, "prompts.md"))
    chosen = [(pid, p) for pid, p in sorted(prompts.items())
              if args.all or p["priority"] == "high" or pid.startswith("b")]
    locs = brand.get("locations") or [{"id": "default", "label": "default"}]
    if args.locations:
        locs = [l for l in locs if l["id"] in args.locations.split(",")]
    else:
        locs = locs[:1]

    for loc in locs:
        path = os.path.join(args.folder, f"paste-pack-{loc['id']}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Paste pack: {loc.get('label', loc['id'])}\n\n")
            f.write(f"Collect from {loc.get('city', '')} {loc.get('country', '')} (be there, or use a VPN set to it).\n\n")
            f.write("For each app: use the consumer app or site, logged in, in a temporary or private chat "
                    "(ChatGPT: Temporary Chat). Paste one prompt per new chat. Wait for the full answer. Copy it "
                    "with the app's copy button (keeps links) and save it under the path shown, replacing "
                    "<app> with: " + ", ".join(apps) + ". For Google, use the AI Mode tab; if a normal search "
                    "shows an AI Overview, also save it as google-aioverview-app.\n\n")
            f.write("Start each file with one line: `date: YYYY-MM-DD`. Don't save errors, login prompts or "
                    "half-finished answers; retry those.\n\n")
            for i, (pid, p) in enumerate(chosen, 1):
                f.write(f"## {i}. {pid}\n\nSave as `answers/<app>/{loc['id']}/{pid}.md`\n\n```\n{p['prompt']}\n```\n\n")
        print(f"Wrote {path}: {len(chosen)} prompts x {len(apps)} apps = {len(chosen) * len(apps)} answers to collect.")


if __name__ == "__main__":
    main()
