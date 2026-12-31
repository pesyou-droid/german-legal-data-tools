#!/usr/bin/env python3
"""Open Legal Data (de.openlegaldata.io) helper — stdlib only, curl fallback.

Anonymous use works. Optional token: set OPENLEGALDATA_TOKEN in the
environment (the raw token only, no "Token " prefix); it is sent as
`Authorization: Token <token>` on REST and MCP requests. Never hard-code
a token, never commit one.

Limits (official API page, checked 2026-12-31):
  anonymous:  REST 100/day/IP, MCP 500/hour/IP
  registered: 1,000/hour shared REST+MCP (free account);
              2,000/hour with a completed profile.
Data licence: ODbL — attribute Open Legal Data when reusing the data.

Usage:
    python3 openlegaldata.py cases Arbeitnehmerüberlassung --limit 5
    python3 openlegaldata.py laws Arbeitnehmerüberlassung
    python3 openlegaldata.py whoami
    python3 openlegaldata.py mcp-tools
    python3 openlegaldata.py mcp-call search_cases '{"text": "..."}'
"""
import argparse
import gzip
import http.client
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://de.openlegaldata.io"
API = BASE + "/api/"
MCP = BASE + "/mcp"
USER_AGENT = "german-legal-data-tools/0.1 (+https://github.com/pesyou-droid/german-legal-data-tools)"


def auth_token():
    """Token from the environment only; tolerate a stray 'Token ' prefix."""
    token = os.environ.get("OPENLEGALDATA_TOKEN", "").strip()
    if token.lower().startswith("token "):
        token = token[6:].strip()
    return token


def headers(extra=None):
    h = {"User-Agent": USER_AGENT,
         "Accept": "application/json, text/event-stream",
         "Accept-Encoding": "gzip"}
    token = auth_token()
    if token:
        h["Authorization"] = "Token " + token
    if extra:
        h.update(extra)
    return h


def _curl_fallback(url, data):
    # Headers (incl. any Authorization) go through curl's stdin config,
    # never argv, so a token cannot leak via the process list.
    config = [f'url = "{url}"', "silent", "show-error", "max-time = 60",
              'write-out = "\\n%{http_code}"']
    for k, v in headers({"Content-Type": "application/json"} if data else None).items():
        if k != "Accept-Encoding":
            config.append(f'header = "{k}: {v}"')
    cmd = ["curl", "-K", "-"]
    if data:  # payload is the query, not a secret; argv is fine for it
        cmd += ["--data-binary", data.decode()]
    out = subprocess.run(cmd, input=("\n".join(config) + "\n").encode(),
                         capture_output=True, timeout=90)
    if out.returncode != 0:
        raise RuntimeError(
            f"curl fallback failed: {out.stderr.decode(errors='ignore')[:500]}")
    body, _, code = out.stdout.rpartition(b"\n")
    return int(code), body


def fetch(url, payload=None):
    """GET (payload None) or POST JSON. Falls back to curl when a local
    proxy truncates large chunked responses for urllib."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers(
        {"Content-Type": "application/json"} if data else None),
        method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (http.client.IncompleteRead, http.client.RemoteDisconnected,
            urllib.error.URLError, ConnectionError, TimeoutError):
        return _curl_fallback(url, data)


def get_json(url):
    status, body = fetch(url)
    if status >= 400:
        raise RuntimeError(f"HTTP {status}: {body[:500].decode(errors='ignore')}")
    return json.loads(body)


def mcp(method, params, req_id=2):
    # initialize first (stateless server observed: no session id returned)
    fetch(MCP, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                           "clientInfo": {"name": "german-legal-data-tools",
                                          "version": "0.1"}}})
    status, body = fetch(MCP, {"jsonrpc": "2.0", "id": req_id,
                               "method": method, "params": params})
    if status >= 400:
        raise RuntimeError(f"MCP HTTP {status}: {body[:500].decode(errors='ignore')}")
    return json.loads(body)


def slim_case(c):
    return {k: c.get(k) for k in
            ("id", "court", "date", "decision_type", "slug", "file_number",
             "ecli", "citing_cases_count") if c.get(k) is not None}


def search(kind, text, limit=5):
    """kind: 'cases' or 'laws'. Returns count + slimmed results."""
    if kind not in ("cases", "laws"):
        raise ValueError("kind must be 'cases' or 'laws'")
    q = urllib.parse.urlencode({"text": text})
    data = get_json(f"{API}{kind}/search/?{q}")
    results = data.get("results", [])[:limit]
    return {"count": data.get("count"),
            "returned": len(results),
            "results": [slim_case(r) if kind == "cases" else r
                        for r in results]}


def search_cases(text, limit=5):
    return search("cases", text, limit)


def search_laws(text, limit=5):
    return search("laws", text, limit)


def whoami():
    return get_json(API + "whoami/")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("cases", "laws"):
        s = sub.add_parser(name, help=f"REST full-text search {name}")
        s.add_argument("text")
        s.add_argument("--limit", type=int, default=5)
    sub.add_parser("whoami", help="REST /api/whoami/ (tier + remaining budget)")
    sub.add_parser("mcp-tools", help="MCP tools/list (names only)")
    s = sub.add_parser("mcp-call", help="MCP tools/call, e.g. search_cases")
    s.add_argument("tool")
    s.add_argument("args_json", nargs="?", default="{}")
    a = p.parse_args()

    try:
        if a.cmd in ("cases", "laws"):
            out = search(a.cmd, a.text, a.limit)
        elif a.cmd == "whoami":
            out = whoami()
        elif a.cmd == "mcp-tools":
            tools = mcp("tools/list", {})["result"]["tools"]
            out = {"count": len(tools), "tools": [t["name"] for t in tools]}
        else:  # mcp-call
            d = mcp("tools/call", {"name": a.tool,
                                   "arguments": json.loads(a.args_json)})
            print(json.dumps(d.get("result", d), ensure_ascii=False, indent=2)[:8000])
            return 0
    except RuntimeError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
