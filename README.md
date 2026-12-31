[![tests](https://github.com/pesyou-droid/german-legal-data-tools/actions/workflows/tests.yml/badge.svg)](https://github.com/pesyou-droid/german-legal-data-tools/actions/workflows/tests.yml)

# German Legal Data Tools｜德国法律数据工具

[English](#english) · [中文](#中文)

## English

Independent, open-source, read-only access to German and EU legal sources
for compliance professionals, researchers, LLM agents, personal assistants
and agent harnesses. Not affiliated with the BMJ, the EU Publications
Office, or Open Legal Data. No paid scraping service, no API key required
for basic use — only free official/open data sources, queried directly.

### Data sources

| Source | What you get | Licence / attribution |
|---|---|---|
| [gesetze-im-internet.de](https://www.gesetze-im-internet.de) (BMJ / juris) | Current consolidated text of German **federal** laws as official XML, incl. amendment status (`standangaben`) and bundle `builddate` | Official works (§ 5 UrhG) |
| [EUR-Lex / CELLAR](https://eur-lex.europa.eu) (EU Publications Office) | EU law metadata (title, date, ELI, entry into force) via SPARQL and full text via CELLAR, by CELEX number | Commission Decision 2011/833/EU — attribution required |
| [Open Legal Data](https://de.openlegaldata.io) | Full-text search over German court decisions and laws (REST + MCP) | Data: **ODbL** — attribute Open Legal Data |

Open Legal Data limits: anonymous REST 100/day/IP, MCP 500/hour/IP;
free registered account 1,000/hour shared REST+MCP (2,000/hour with a
completed profile). Optional token via environment variable only:

```sh
export OPENLEGALDATA_TOKEN="<your token>"   # never commit this
```

### Routing — which source for which question

- **Federal statute text / one section** → gesetze.py (official; check
  `builddate` and amendment notes before citing — recently enacted
  amending laws may be flagged there before full incorporation).
- **EU regulation/directive by CELEX** → eurlex.py (CELLAR is the machine
  route; the EUR-Lex web UI may challenge scripted clients).
- **Court decisions / finding relevant law** → openlegaldata.py search,
  then verify the statute text against the official source above.
- **German state law, state courts, Austrian law, article-level EU
  extraction** → optional supplement
  [metaneutrons/german-legal-mcp](https://github.com/metaneutrons/german-legal-mcp);
  treat as a lead and verify officially.
- **AÜG permit-holder register screening** (staffing suppliers) →
  companion project
  [pesyou-droid/aueg-register-screen](https://github.com/pesyou-droid/aueg-register-screen);
  intentionally not duplicated here.

### 1. Agent skill / plugin (preferred)

Portable Agent Plugins manifest: `plugin.json`. Agent Skill:
`skills/german-legal-data-tools/SKILL.md` — install/import that directory
with your agent's skill or plugin mechanism. The skill uses MCP first
when configured, then the CLI scripts, otherwise the official websites.
Not bound to any specific assistant, LLM or harness.

### 2. CLI — Python 3.10+, standard library only

```sh
# AÜG § 1 current text + version metadata
python3 scripts/gesetze.py AÜG --section "§ 1"
python3 scripts/gesetze.py --list-slugs

# GDPR metadata by CELEX (German title; --lang ENG for English)
python3 scripts/eurlex.py 32016R0679
python3 scripts/eurlex.py 32016R0679 --download-xhtml gdpr.xhtml

# German case search / law search / quota check
python3 scripts/openlegaldata.py cases Arbeitnehmerüberlassung --limit 5
python3 scripts/openlegaldata.py laws Arbeitnehmerüberlassung
python3 scripts/openlegaldata.py whoami
```

All output is JSON to stdout.

### 3. Model Context Protocol (MCP) — local stdio

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-mcp.txt
.venv/bin/python scripts/mcp_server.py
```

Configure any MCP client supporting local stdio, e.g.:

```json
{
  "mcpServers": {
    "german-legal-data-tools": {
      "command": "/absolute/path/to/german-legal-data-tools/.venv/bin/python",
      "args": ["/absolute/path/to/german-legal-data-tools/scripts/mcp_server.py"],
      "env": { "OPENLEGALDATA_TOKEN": "" }
    }
  }
}
```

Tools: `fetch_german_law(abbrev?, slug?, section?)`,
`eurlex_lookup(celex, lang?)`, `search_cases(text, limit?)`,
`search_laws(text, limit?)`. Harnesses without MCP can call the CLI or
import `fetch_german_law` / `eurlex_lookup` / `search_cases` /
`search_laws` from `scripts/`. No hosted endpoint is provided.

### Tests

```sh
python3 -m unittest discover -s tests -v
```

Offline unit tests (parsing, slug mapping, query building, token
handling). Live smoke checks are the CLI examples above.

### Disclaimer

Research tooling only, **not legal advice**. Search indexes are leads:
verify every citation against the official source (gesetze-im-internet.de,
EUR-Lex/CELLAR, court/authority originals), including version and date,
before relying on it. The MIT licence covers this project's original code
and documentation, not third-party data, which remains under its own terms
(ODbL, Decision 2011/833/EU, § 5 UrhG as applicable).

Version 0.1.0. Contributions welcome via issues and pull requests.

---

## 中文

面向合规从业者、研究者、LLM 智能体、个人助理及 Agent Harness 的独立开源只读工具，检索德国与欧盟法律数据源。与德国联邦司法部（BMJ）、欧盟出版局、Open Legal Data 均无隶属关系。不用付费抓取服务，基本使用无需 API 密钥——只直连免费官方与开放数据源。

### 数据源

| 来源 | 内容 | 许可 / 署名 |
|---|---|---|
| [gesetze-im-internet.de](https://www.gesetze-im-internet.de)（BMJ / juris） | 德国**联邦**法律现行合并文本官方 XML，含修改状态（`standangaben`）与数据包 `builddate` | 官方作品（§ 5 UrhG） |
| [EUR-Lex / CELLAR](https://eur-lex.europa.eu)（欧盟出版局） | 按 CELEX 号查欧盟法元数据（标题、日期、ELI、生效日，SPARQL）与全文（CELLAR） | 欧盟委员会决定 2011/833/EU，须署名 |
| [Open Legal Data](https://de.openlegaldata.io) | 德国判例与法条全文搜索（REST + MCP） | 数据 **ODbL**，须署名 Open Legal Data |

Open Legal Data 限额：匿名 REST 100 次/天/IP、MCP 500 次/小时/IP；免费注册账号 1,000 次/小时（REST+MCP 共用，完善资料后 2,000 次/小时）。可选 token 只走环境变量：

```sh
export OPENLEGALDATA_TOKEN="<你的 token>"   # 切勿提交到仓库
```

### 路由——什么问题查哪个源

- **联邦法律条文 / 单条** → gesetze.py（官方源；引用前核 `builddate` 与修改法提示，新修改法可能先以提示形式出现、尚未完全并入）。
- **欧盟条例/指令（CELEX）** → eurlex.py（CELLAR 是机器通道；EUR-Lex 网页对脚本访问可能有验证拦截）。
- **判例 / 找相关法条** → openlegaldata.py 搜索，再回官方源核条文。
- **德国州法、州法院、奥地利法、欧盟法按条提取** → 可选补充 [metaneutrons/german-legal-mcp](https://github.com/metaneutrons/german-legal-mcp)，作线索、回官方源核。
- **AÜG 许可名录筛查**（劳务供应商）→ 配套项目 [pesyou-droid/aueg-register-screen](https://github.com/pesyou-droid/aueg-register-screen)，本项目不重复实现。

### 1. Agent Skill / 插件（优先）

可移植插件清单 `plugin.json`；技能在 `skills/german-legal-data-tools/SKILL.md`，按你的智能体技能/插件机制安装导入。技能优先用 MCP，其次 CLI 脚本，最后官网直查。不绑定任何特定助理、LLM 或 harness。

### 2. CLI 命令行——Python 3.10+，仅标准库

```sh
# AÜG 第 1 条现行条文 + 版本元数据
python3 scripts/gesetze.py AÜG --section "§ 1"
python3 scripts/gesetze.py --list-slugs

# 按 CELEX 查 GDPR 元数据（默认德语标题，--lang ENG 英文）
python3 scripts/eurlex.py 32016R0679
python3 scripts/eurlex.py 32016R0679 --download-xhtml gdpr.xhtml

# 判例搜索 / 法条搜索 / 限额查看
python3 scripts/openlegaldata.py cases Arbeitnehmerüberlassung --limit 5
python3 scripts/openlegaldata.py laws Arbeitnehmerüberlassung
python3 scripts/openlegaldata.py whoami
```

输出均为 JSON（stdout）。

### 3. MCP——本地 stdio

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-mcp.txt
.venv/bin/python scripts/mcp_server.py
```

工具：`fetch_german_law`、`eurlex_lookup`、`search_cases`、`search_laws`。不支持 MCP 的 harness 可调用 CLI，或从 `scripts/` 导入同名函数。不提供托管端点。

### 测试

```sh
python3 -m unittest discover -s tests -v
```

离线单元测试（解析、缩写映射、查询构建、token 处理）；联网冒烟即上面的 CLI 示例。

### 免责声明

仅为研究工具，**不构成法律意见**。搜索索引只是线索：引用前务必回官方源（gesetze-im-internet.de、EUR-Lex/CELLAR、法院/机关原文）核对版本与日期。MIT 许可证仅涵盖本项目原创代码与文档，第三方数据仍受其自身条款约束（ODbL、2011/833/EU、§ 5 UrhG）。

当前版本 0.1.0。欢迎 Issues 与 Pull Requests。

## Glama

Listed on [Glama MCP servers](https://glama.ai/mcp/servers/pesyou-droid/german-legal-data-tools) — browse its tools, check its quality score, and test it online with the [MCP Inspector](https://glama.ai/mcp/inspector).

## Paid toolkit

Need the applied layer? The [German Labour & Privacy Toolkit: AÜG + GDPR](https://www.agensi.io/skills/german-labour-privacy-toolkit-a-g-gdpr) on Agensi adds the AÜG supplier audit playbook, GDPR enforcement patterns from 124 regulator cases, and ready templates (supplier register, audit report, 15-point self-check).
