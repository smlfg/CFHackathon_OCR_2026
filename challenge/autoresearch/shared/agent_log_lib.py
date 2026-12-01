"""Token totals and last tool call of an OpenCode --format json log (shared by agent_log.py / export_obs.py)."""
import json


def tokens_and_last(path):
    tok, last = dict(input=0, output=0, reasoning=0, cache_read=0, steps=0), ""
    for l in open(path, errors="replace"):
        try:
            p = json.loads(l).get("part", {})
        except ValueError:
            continue
        if p.get("type") == "step-finish" and "tokens" in p:
            t = p["tokens"]; tok["steps"] += 1
            for k in ("input", "output", "reasoning"):
                tok[k] += t.get(k, 0)
            tok["cache_read"] += t.get("cache", {}).get("read", 0)
        if p.get("type") == "tool":
            i = p["state"].get("input", {})
            last = f"{p['tool']}: {i.get('command') or i.get('filePath') or ''}"
    return tok, last
