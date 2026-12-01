"""agent_log.py LOG [--tools] -> tool calls (status, command, output head) and token totals of an OpenCode JSON log."""
import json, sys
tok = dict(input=0, output=0, reasoning=0, cache_read=0, steps=0)
for l in open(sys.argv[1]):
    try: e = json.loads(l)
    except ValueError: continue
    p = e.get("part", {})
    if p.get("type") == "step-finish" and "tokens" in p:
        t = p["tokens"]; tok["steps"] += 1
        for k in ("input", "output", "reasoning"): tok[k] += t.get(k, 0)
        tok["cache_read"] += t.get("cache", {}).get("read", 0)
    if "--tools" in sys.argv and p.get("type") == "tool":
        s = p["state"]; i = s.get("input", {})
        cmd = i.get("command") or i.get("filePath") or str(i)[:120]
        out = str(s.get("output") or s.get("error") or "")[:100].replace("\n", " ")
        print(f"[{p['tool']}] {s.get('status')} :: {cmd[:160]}\n      -> {out}")
print("TOKENS", json.dumps(tok))
