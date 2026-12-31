#!/usr/bin/env python3
"""EUR-Lex / CELLAR helper — official EU Publications Office, stdlib only.

Metadata via public SPARQL endpoint (no key):
  https://publications.europa.eu/webapi/rdf/sparql
Full text via CELLAR content negotiation (no key):
  https://publications.europa.eu/resource/celex/<CELEX>
  with Accept: application/xhtml+xml and Accept-Language: deu|eng|...
Human EUR-Lex URL (scripted clients may get an HTTP 202 challenge there;
CELLAR is the machine route):
  https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:<CELEX>

Reuse of EU Publications Office content: Commission Decision 2011/833/EU,
attribution required.

Usage:
    python3 eurlex.py 32016R0679            # GDPR metadata (German title)
    python3 eurlex.py 32016R0679 --lang ENG
    python3 eurlex.py 32016R0679 --download-xhtml gdpr.xhtml
"""
import argparse
import gzip
import json
import re
import urllib.parse
import urllib.request

SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
USER_AGENT = "german-legal-data-tools/0.1 (+https://github.com/pesyou-droid/german-legal-data-tools)"
UA = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}


def validate_celex(celex):
    celex = (celex or "").strip().upper()
    if not re.fullmatch(r"[0-9][0-9A-Z]{4,}", celex):
        raise ValueError(f"bad CELEX: {celex!r}")
    return celex


def validate_lang(lang3):
    lang3 = (lang3 or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", lang3):
        raise ValueError("lang must be ISO 639-3, e.g. DEU ENG")
    return lang3


def build_sparql_query(celex, lang3):
    celex = validate_celex(celex)
    lang3 = validate_lang(lang3)
    return f"""
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?work ?celex ?title ?date ?eli ?inforce WHERE {{
  ?work cdm:resource_legal_id_celex ?celex .
  FILTER(STR(?celex) = "{celex}")
  OPTIONAL {{ ?work cdm:work_date_document ?date }}
  OPTIONAL {{ ?work cdm:resource_legal_eli ?eli }}
  OPTIONAL {{ ?work <http://publications.europa.eu/ontology/cdm#resource_legal_date_entry-into-force> ?inforce }}
  OPTIONAL {{
    ?exp cdm:expression_belongs_to_work ?work ;
         cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/{lang3}> ;
         cdm:expression_title ?title .
  }}
}} LIMIT 5"""


def fetch(url, headers):
    req = urllib.request.Request(url, headers={**UA, **headers})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        return r.status, r.geturl(), r.headers.get_content_type(), body


def parse_sparql_results(body):
    data = json.loads(body)
    return [{k: v["value"] for k, v in b.items()}
            for b in data["results"]["bindings"]]


def metadata(celex, lang3="DEU"):
    query = build_sparql_query(celex, lang3)
    url = SPARQL + "?" + urllib.parse.urlencode({"query": query})
    _status, _final, _ctype, body = fetch(
        url, {"Accept": "application/sparql-results+json"})
    return parse_sparql_results(body)


def eurlex_lookup(celex, lang="DEU", download_xhtml=None):
    """Programmatic interface: CELLAR metadata + canonical URLs."""
    celex = validate_celex(celex)
    lang3 = validate_lang(lang)
    rows = metadata(celex, lang3)
    lang2 = {"DEU": "DE", "ENG": "EN", "FRA": "FR"}.get(lang3, "EN")
    out = {
        "celex": celex,
        "sparql_rows": rows,
        "eurlex_url": f"https://eur-lex.europa.eu/legal-content/{lang2}/TXT/?uri=CELEX:{celex}",
        "cellar_text_url": f"https://publications.europa.eu/resource/celex/{celex}",
        "cellar_headers": {"Accept": "application/xhtml+xml",
                           "Accept-Language": lang3.lower()},
    }
    if download_xhtml:
        status, final, ctype, body = fetch(
            out["cellar_text_url"],
            {"Accept": "application/xhtml+xml",
             "Accept-Language": lang3.lower()})
        with open(download_xhtml, "wb") as f:
            f.write(body)
        out["download"] = {"status": status, "final_url": final,
                           "content_type": ctype, "bytes": len(body),
                           "path": download_xhtml}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("celex", help="e.g. 32016R0679 (GDPR)")
    p.add_argument("--lang", default="DEU", help="ISO 639-3, default DEU")
    p.add_argument("--download-xhtml", metavar="PATH",
                   help="also download full XHTML text to PATH")
    a = p.parse_args()
    try:
        out = eurlex_lookup(a.celex, a.lang, a.download_xhtml)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
