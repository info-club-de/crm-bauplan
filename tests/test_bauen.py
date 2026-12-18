"""Tests gegen ein nachgebautes Close, ohne Netz."""
from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import ansichten  # noqa: E402
import bauen  # noqa: E402

PLAN = json.loads((WURZEL / "bauplan.json").read_text(encoding="utf-8"))


class FalschesClose:
    def __init__(self, **daten: list[dict]):
        self.daten = {"status/lead": [], "custom_field/lead": [], "custom_activity": [], "custom_field/activity": [], "saved_search": [], **daten}

    def liste(self, pfad: str) -> list[dict]:
        return list(self.daten[pfad])

    def anlegen(self, pfad: str, daten: dict) -> dict:
        neu = {**daten, "id": f"{pfad}-{len(self.daten[pfad])}"}
        self.daten[pfad] = [*self.daten[pfad], neu]
        return neu


def still(_: str) -> None:
    return None


class BauenTest(unittest.TestCase):
    def setUp(self) -> None:
        mock.patch("bauen.time.sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_ohne_bauen_wird_nichts_geschrieben(self) -> None:
        close = FalschesClose()
        self.assertGreater(bauen.baue(close, PLAN, False, still), 0)
        self.assertTrue(all(not liste for liste in close.daten.values()))

    def test_vorschau_und_bau_zaehlen_gleich(self) -> None:
        self.assertEqual(bauen.baue(FalschesClose(), PLAN, False, still), bauen.baue(FalschesClose(), PLAN, True, still))

    def test_zweiter_lauf_hat_nichts_zu_tun(self) -> None:
        close = FalschesClose()
        bauen.baue(close, PLAN, True, still)
        self.assertEqual(bauen.baue(close, PLAN, True, still), 0)

    def test_reihenfolge(self) -> None:
        close = FalschesClose()
        bauen.baue(close, PLAN, True, still)
        self.assertEqual([s["label"] for s in close.daten["status/lead"]], PLAN["status"])
        self.assertEqual(close.daten["saved_search"][-1]["name"], "01 Neu, sofort anrufen")

    def test_fremde_status_bleiben_und_werden_genannt(self) -> None:
        close, zeilen = FalschesClose(**{"status/lead": [{"label": "Potential", "id": "alt"}]}), []
        bauen.baue(close, PLAN, True, zeilen.append)
        self.assertEqual(close.daten["status/lead"][0]["id"], "alt")
        self.assertTrue(any("Potential" in z for z in zeilen))

    def test_fragen_haengen_am_richtigen_formular(self) -> None:
        close = FalschesClose()
        bauen.baue(close, PLAN, True, still)
        ids = {f["name"]: f["id"] for f in close.daten["custom_activity"]}
        for formular in PLAN["formulare"]:
            fragen = [f["name"] for f in close.daten["custom_field/activity"] if f["custom_activity_type_id"] == ids[formular["name"]]]
            self.assertEqual(fragen, [f["name"] for f in formular["felder"]])


class AnsichtenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.liste = ansichten.alle_ansichten({s: s for s in PLAN["status"]}, {f["name"]: f["name"] for f in PLAN["lead_felder"]})

    def test_14_verschiedene_namen_in_reihenfolge(self) -> None:
        namen = [a["name"] for a in self.liste]
        self.assertEqual(len(set(namen)), 14)
        self.assertEqual(namen, sorted(namen))

    def test_jede_anrufzahl_gehoert_zu_genau_einer_liste(self) -> None:
        for anrufe in range(11):
            treffer = [a["name"] for a in self.liste[:6] if self._passt(a["s_query"]["query"], anrufe)]
            self.assertEqual(len(treffer), 1 if anrufe < 10 else 0, f"{anrufe} Anrufe: {treffer}")

    def _passt(self, teil: dict, anrufe: int) -> bool:
        if teil["type"] in ("and", "or"):
            return (all if teil["type"] == "and" else any)(self._passt(t, anrufe) for t in teil["queries"])
        if teil.get("field", {}).get("field_name") != "num_outgoing_calls":
            return True
        grenze = teil["condition"]
        return grenze.get("gte", 0) <= anrufe < grenze["lt"]


class NetzTest(unittest.TestCase):
    def _fehler(self, code: int) -> urllib.error.HTTPError:
        return urllib.error.HTTPError("https://api.close.com", code, "", {"Retry-After": "1"}, io.BytesIO(b"nein"))

    def test_wartet_bei_zu_vielen_anfragen(self) -> None:
        antwort = mock.MagicMock()
        antwort.__enter__.return_value.read.return_value = b'{"id": "1"}'
        with mock.patch("bauen.time.sleep"), mock.patch("urllib.request.urlopen", side_effect=[self._fehler(429), antwort]):
            self.assertEqual(bauen.Close("x").anlegen("status/lead", {"label": "Neu"}), {"id": "1"})

    def test_schreiben_wird_nach_netzfehler_nicht_wiederholt(self) -> None:
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("weg")) as offen, self.assertRaises(bauen.CloseFehler):
            bauen.Close("x").anlegen("status/lead", {"label": "Neu"})
        self.assertEqual(offen.call_count, 1)

    def test_lesen_wird_bei_kurzem_ausfall_wiederholt(self) -> None:
        antwort = mock.MagicMock()
        antwort.__enter__.return_value.read.return_value = b'{"data": [], "has_more": false}'
        with mock.patch("bauen.time.sleep"), mock.patch("urllib.request.urlopen", side_effect=[self._fehler(503), antwort]):
            self.assertEqual(bauen.Close("x").liste("status/lead"), [])

    def test_schreiben_wird_bei_ausfall_nicht_wiederholt(self) -> None:
        with mock.patch("urllib.request.urlopen", side_effect=self._fehler(503)) as offen, self.assertRaises(bauen.CloseFehler):
            bauen.Close("x").anlegen("status/lead", {"label": "Neu"})
        self.assertEqual(offen.call_count, 1)

    def test_kaputte_antworten_werden_zur_klaren_meldung(self) -> None:
        for inhalt in (b"<html>", b"{}", TimeoutError("zu langsam")):
            antwort = mock.MagicMock()
            antwort.__exit__.return_value = False
            antwort.__enter__.return_value.read.side_effect = [inhalt] * bauen.VERSUCHE
            with self.subTest(inhalt), mock.patch("bauen.time.sleep"), mock.patch("urllib.request.urlopen", return_value=antwort), self.assertRaises(bauen.CloseFehler):
                bauen.Close("x").liste("status/lead")

    def test_abbruch_mit_strg_c_sagt_wie_es_weitergeht(self) -> None:
        ausgabe = io.StringIO()
        with mock.patch.dict("os.environ", {"CLOSE_API_KEY": "x"}), mock.patch("sys.argv", ["bauen.py"]), \
                mock.patch("bauen.baue", side_effect=KeyboardInterrupt), mock.patch("sys.stderr", ausgabe):
            self.assertEqual(bauen.main(), 1)
        self.assertIn("nochmal starten", ausgabe.getvalue())

    def test_schluessel_steht_nie_in_der_fehlermeldung(self) -> None:
        with mock.patch("urllib.request.urlopen", side_effect=self._fehler(401)), self.assertRaises(bauen.CloseFehler) as fehler:
            bauen.Close("geheim123").liste("status/lead")
        self.assertNotIn("geheim123", str(fehler.exception))


if __name__ == "__main__":
    unittest.main()
