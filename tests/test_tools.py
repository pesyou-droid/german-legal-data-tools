"""Offline unit tests (mocked network). Run: python3 -m unittest discover -s tests -v"""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import eurlex
import gesetze
import openlegaldata

SAMPLE_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<dokumente builddate="20261229215601" doknr="BJNR000000000">
  <norm>
    <metadaten>
      <jurabk>TestG</jurabk><kurzue>Testgesetz</kurzue>
      <langue>Gesetz zum Testen</langue>
      <ausfertigung-datum>2020-01-01</ausfertigung-datum>
      <fundstelle>BGBl I 2020, 1</fundstelle>
      <standangabe><standtyp>Stand</standtyp>
        <standkommentar>zuletzt geaendert 2025</standkommentar></standangabe>
      <enbez>\xc2\xa7 1</enbez><titel>Zweck</titel>
    </metadaten>
    <textdaten><text>Dieses Gesetz dient dem Test.</text></textdaten>
  </norm>
  <norm>
    <metadaten><enbez>\xc2\xa7 2</enbez><titel>Geltung</titel></metadaten>
    <textdaten><text>Es gilt ueberall.</text></textdaten>
  </norm>
</dokumente>"""


class GesetzeTests(unittest.TestCase):
    def test_slug_mapping_case_insensitive(self):
        self.assertEqual(gesetze.resolve_slug("AÜG"), "a_g")
        self.assertEqual(gesetze.resolve_slug("arbzg"), "arbzg")
        self.assertEqual(gesetze.resolve_slug("MiLoG"), "milog")
        self.assertEqual(gesetze.resolve_slug(slug="bgb"), "bgb")

    def test_unknown_abbrev_rejected(self):
        with self.assertRaises(ValueError):
            gesetze.resolve_slug("NOPE")
        with self.assertRaises(ValueError):
            gesetze.resolve_slug(slug="../etc/passwd")

    def test_parse_law_xml(self):
        info, root = gesetze.parse_law_xml(SAMPLE_XML)
        self.assertEqual(info["jurabk"], "TestG")
        self.assertEqual(info["builddate"], "20261229215601")
        self.assertEqual(info["section_count"], 2)
        self.assertEqual(info["standangaben"][0]["typ"], "Stand")
        self.assertIn("Test", gesetze.section_text(root, "§ 1"))
        self.assertIsNone(gesetze.section_text(root, "§ 99"))


class EurlexTests(unittest.TestCase):
    def test_celex_validation(self):
        self.assertEqual(eurlex.validate_celex("32016r0679"), "32016R0679")
        with self.assertRaises(ValueError):
            eurlex.validate_celex("GDPR")
        with self.assertRaises(ValueError):
            eurlex.validate_celex('32016R0679" } DROP')

    def test_lang_validation(self):
        self.assertEqual(eurlex.validate_lang("deu"), "DEU")
        with self.assertRaises(ValueError):
            eurlex.validate_lang("DE")

    def test_sparql_query_building(self):
        q = eurlex.build_sparql_query("32016R0679", "DEU")
        self.assertIn('FILTER(STR(?celex) = "32016R0679")', q)
        self.assertIn("authority/language/DEU", q)

    def test_parse_sparql_results(self):
        body = json.dumps({"results": {"bindings": [
            {"title": {"value": "Verordnung"}, "date": {"value": "2016-04-27"}}]}})
        rows = eurlex.parse_sparql_results(body)
        self.assertEqual(rows[0]["date"], "2016-04-27")


class OpenLegalDataTests(unittest.TestCase):
    def test_token_from_env_only(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertNotIn("Authorization", openlegaldata.headers())
        with mock.patch.dict(os.environ, {"OPENLEGALDATA_TOKEN": "abc123"}):
            self.assertEqual(openlegaldata.headers()["Authorization"],
                             "Token abc123")
        with mock.patch.dict(os.environ, {"OPENLEGALDATA_TOKEN": "Token abc123"}):
            self.assertEqual(openlegaldata.headers()["Authorization"],
                             "Token abc123")

    def test_search_url_and_slimming(self):
        payload = {"count": 1839, "results": [
            {"id": 1, "court": "BAG", "date": "2024-01-01",
             "file_number": "1 AZR 1/24", "content": "long text dropped"}]}
        with mock.patch.object(openlegaldata, "get_json",
                               return_value=payload) as gj:
            out = openlegaldata.search_cases("Arbeitnehmerüberlassung", 5)
        url = gj.call_args[0][0]
        self.assertIn("/api/cases/search/?text=", url)
        self.assertEqual(out["count"], 1839)
        self.assertNotIn("content", out["results"][0])
        self.assertEqual(out["results"][0]["court"], "BAG")

    def test_search_kind_validation(self):
        with self.assertRaises(ValueError):
            openlegaldata.search("people", "x")


if __name__ == "__main__":
    unittest.main()
