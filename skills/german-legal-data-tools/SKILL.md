---
name: german-legal-data-tools
description: Retrieve German and EU legal sources from free official/open data — current federal law text (gesetze-im-internet.de), EU law by CELEX (EUR-Lex/CELLAR), and German case/law search (Open Legal Data). Use for statute text, EU regulations/directives, and court-decision research. Read-only; verify citations against official sources.
---

# German Legal Data Tools｜德国法律数据工具

Independent, read-only access to three free official/open legal data
sources. Not affiliated with the BMJ, the EU Publications Office, or
Open Legal Data. Works with any LLM/agent harness: use the MCP server
when configured, otherwise the CLI scripts, otherwise the official
websites directly. Report limitations honestly if none are available.

## Routing — which source for which question

| Question | Source | Tool |
|---|---|---|
| Current text of a German **federal** law / one section | gesetze-im-internet.de (BMJ/juris, official) | `fetch_german_law` / `scripts/gesetze.py AÜG --section "§ 1"` |
| EU regulation/directive metadata or full text by CELEX | EUR-Lex / CELLAR (EU Publications Office) | `eurlex_lookup` / `scripts/eurlex.py 32016R0679` |
| German court decisions, case-law search | Open Legal Data (ODbL) | `search_cases` / `scripts/openlegaldata.py cases <text>` |
| Finding which law governs a topic | Open Legal Data law search, then verify text officially | `search_laws`, then `fetch_german_law` |
| German **state** law, state courts, Austrian law, article-level EU extraction | Optional supplement: [metaneutrons/german-legal-mcp](https://github.com/metaneutrons/german-legal-mcp) | external MCP; verify against official sources |
| Screening a staffing supplier against the BA AÜG permit-holder register | Companion project: [pesyou-droid/aueg-register-screen](https://github.com/pesyou-droid/aueg-register-screen) | do not duplicate here |

## Rules

1. **Verify citations against official sources.** Search results and
   third-party indexes are leads. Before quoting in a formal document,
   check the official text, version and date: for federal laws the
   `builddate` and `standangaben` (amendment status) returned by
   gesetze.py; for EU law the CELLAR/EUR-Lex consolidated version.
2. **Respect rate limits.** Open Legal Data anonymous: REST 100/day/IP,
   MCP 500/hour/IP. Registered (free account): 1,000/hour shared.
   Check `whoami` before batch work; estimate request counts first.
   Token only via the `OPENLEGALDATA_TOKEN` environment variable.
3. **Attribute data.** Open Legal Data content is ODbL — attribute
   Open Legal Data. EU Publications Office content: Decision
   2011/833/EU, attribution required. Federal laws are official works
   (§ 5 UrhG).
4. **No legal advice.** Output is source material for research; legal
   assessment remains with qualified humans.

## CLI quick reference

```sh
python3 scripts/gesetze.py AÜG --section "§ 1"
python3 scripts/eurlex.py 32016R0679 --lang DEU
python3 scripts/openlegaldata.py cases Arbeitnehmerüberlassung --limit 5
python3 scripts/openlegaldata.py whoami
```

Python 3.10+, standard library only. MCP: see README (`scripts/mcp_server.py`,
local stdio, tools `fetch_german_law`, `eurlex_lookup`, `search_cases`,
`search_laws`).
