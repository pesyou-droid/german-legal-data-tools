"""Local stdio MCP server wrapping the three legal-data helpers.

Requires the official Python MCP SDK (see requirements-mcp.txt):
    python3 -m venv .venv && .venv/bin/pip install -r requirements-mcp.txt
    .venv/bin/python scripts/mcp_server.py

Optional: set OPENLEGALDATA_TOKEN in the environment for the registered
Open Legal Data rate tier. No hosted endpoint is provided.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP

import eurlex
import gesetze
import openlegaldata

mcp = FastMCP("german-legal-data-tools")


@mcp.tool()
def fetch_german_law(abbrev: str = "", slug: str = "", section: str = "") -> dict:
    """Official current text of a German federal law from
    gesetze-im-internet.de (BMJ/juris). Pass an abbreviation (e.g. "AÜG")
    or a raw slug, optionally one section (e.g. "§ 1"). Returns metadata
    incl. builddate/amendment status — check those before citing."""
    return gesetze.fetch_german_law(abbrev or None, slug or None,
                                    section or None)


@mcp.tool()
def eurlex_lookup(celex: str, lang: str = "DEU") -> dict:
    """EU law metadata by CELEX number via EUR-Lex/CELLAR (EU Publications
    Office, no key). lang is ISO 639-3 (DEU, ENG, ...). Returns title,
    document date, ELI, entry-into-force and canonical URLs."""
    return eurlex.eurlex_lookup(celex, lang)


@mcp.tool()
def search_cases(text: str, limit: int = 5) -> dict:
    """Full-text search of German court decisions via Open Legal Data
    (ODbL data; attribute Open Legal Data). Anonymous: REST 100/day/IP;
    set OPENLEGALDATA_TOKEN for the registered 1,000/hour tier."""
    return openlegaldata.search_cases(text, limit)


@mcp.tool()
def search_laws(text: str, limit: int = 5) -> dict:
    """Full-text search of German laws via Open Legal Data (ODbL data;
    attribute Open Legal Data). For the authoritative current text of a
    federal law, follow up with fetch_german_law."""
    return openlegaldata.search_laws(text, limit)


if __name__ == "__main__":
    mcp.run(transport="stdio")
