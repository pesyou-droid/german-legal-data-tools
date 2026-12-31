#!/usr/bin/env python3
"""gesetze-im-internet.de (BMJ / juris) helper — official, stdlib only.

Per-law XML bundle: https://www.gesetze-im-internet.de/<slug>/xml.zip
Human page:         https://www.gesetze-im-internet.de/<slug>/index.html

Known abbreviations are mapped below; any other slug can be passed
directly with --slug. German federal laws are official works
(amtliche Werke, § 5 UrhG). The portal publishes only the current
consolidated version: the XML <standangabe> lines state the amendment
status and <dokumente builddate> states when the bundle was built.
Always check builddate / standangaben before citing — recently enacted
amending laws may be noted there before they are fully incorporated.

Usage:
    python3 gesetze.py AÜG --section "§ 1"
    python3 gesetze.py --slug bgb --section "§ 242"
    python3 gesetze.py --list-slugs
"""
import argparse
import io
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

SLUGS = {
    "AÜG": "a_g", "AUEG": "a_g",
    "ARBZG": "arbzg",
    "MILOG": "milog",
    "SCHWARZARBG": "schwarzarbg_2004",
    "BDSG": "bdsg_2018",
    "BGB": "bgb", "GG": "gg", "STGB": "stgb",
    "KSCHG": "kschg", "BETRVG": "betrvg", "AGG": "agg",
    "ENTGFG": "entgfg", "BURLG": "burlg", "TZBFG": "tzbfg",
    "ARBSCHG": "arbschg", "JARBSCHG": "jarbschg", "MUSCHG": "muschg",
    "SGB4": "sgb_4", "SGB_4": "sgb_4",
}
BASE = "https://www.gesetze-im-internet.de"
USER_AGENT = "german-legal-data-tools/0.1 (+https://github.com/pesyou-droid/german-legal-data-tools)"


def resolve_slug(abbrev=None, slug=None):
    """Resolve an abbreviation (case-insensitive) or raw slug."""
    resolved = slug or SLUGS.get((abbrev or "").strip().upper())
    if not resolved or not re.fullmatch(r"[a-z0-9_]+", resolved):
        raise ValueError(
            f"unknown abbreviation {abbrev!r}; use --slug "
            f"(known: {', '.join(sorted(SLUGS))})")
    return resolved


def text_of(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else None


def parse_law_xml(xml_bytes):
    """Parse one gesetze-im-internet XML document into metadata + sections."""
    root = ET.fromstring(xml_bytes)
    first_norm = root.find("norm")
    meta = first_norm.find("metadaten") if first_norm is not None else None

    def m(tag):
        return text_of(meta.find(tag)) if meta is not None else None

    stand = []
    if meta is not None:
        for s in meta.findall("standangabe"):
            stand.append({"typ": text_of(s.find("standtyp")),
                          "kommentar": text_of(s.find("standkommentar"))})
    sections = []
    for norm in root.findall("norm"):
        md = norm.find("metadaten")
        if md is None:
            continue
        enbez, titel = text_of(md.find("enbez")), text_of(md.find("titel"))
        if enbez:
            sections.append({"enbez": enbez, "titel": titel})
    info = {
        "builddate": root.get("builddate"),
        "doknr": root.get("doknr"),
        "jurabk": m("jurabk"),
        "kurzue": m("kurzue"),
        "langue": m("langue"),
        "ausfertigung_datum": m("ausfertigung-datum"),
        "fundstelle": m("fundstelle"),
        "standangaben": stand,
        "section_count": len(sections),
        "sections_first_10": sections[:10],
    }
    return info, root


def section_text(root, wanted):
    for norm in root.findall("norm"):
        md = norm.find("metadaten")
        if md is not None and text_of(md.find("enbez")) == wanted:
            td = norm.find("textdaten")
            return text_of(td) if td is not None else None
    return None


def fetch_law(slug):
    """Download and parse the official XML bundle for one law."""
    url = f"{BASE}/{slug}/xml.zip"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        last_modified = r.headers.get("Last-Modified")
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in z.namelist() if n.endswith(".xml")]
    if not names:
        raise ValueError(f"no XML file in bundle for slug {slug!r}")
    info, root = parse_law_xml(z.read(names[0]))
    info.update({
        "slug": slug,
        "xml_url": url,
        "html_url": f"{BASE}/{slug}/index.html",
        "zip_bytes": len(data),
        "xml_file": names[0],
        "last_modified_header": last_modified,
    })
    return info, root


def fetch_german_law(abbrev=None, slug=None, section=None):
    """Programmatic interface: law metadata, optionally one section's text."""
    resolved = resolve_slug(abbrev, slug)
    info, root = fetch_law(resolved)
    if section:
        info["section"] = {"enbez": section,
                           "text": section_text(root, section)}
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("abbrev", nargs="?", help="e.g. AÜG ArbZG MiLoG SchwarzArbG BDSG")
    p.add_argument("--slug", help="raw gesetze-im-internet slug, overrides abbrev")
    p.add_argument("--section", help='also print one section, e.g. "§ 1"')
    p.add_argument("--list-slugs", action="store_true")
    a = p.parse_args()
    if a.list_slugs:
        print(json.dumps(SLUGS, ensure_ascii=False, indent=2))
        return 0
    try:
        info = fetch_german_law(a.abbrev, a.slug, a.section)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
