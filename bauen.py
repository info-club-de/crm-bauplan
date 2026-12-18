#!/usr/bin/env python3
"""Baut den CRM-Bauplan in ein Close-Konto.

    python3 bauen.py            zeigt nur, was angelegt würde
    python3 bauen.py --bauen    legt es an

Vorhandenes bleibt, wie es ist: Das Skript legt nur an, was fehlt, und löscht nie etwas.
Der API-Schlüssel kommt aus der Umgebungsvariable CLOSE_API_KEY.
"""
from __future__ import annotations

import argparse
import base64
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

from ansichten import alle_ansichten

API = "https://api.close.com/api/v1/"
VERSUCHE = 5
SEITE = 100
WARTEN_HOECHSTENS = 60.0
KURZ_WEG = {500, 502, 503, 504}  # Close ist kurz nicht erreichbar
PAUSE_ANSICHTEN = 1.1  # Close sortiert Ansichten nach Anlagezeit
PLAN = Path(__file__).resolve().parent / "bauplan.json"


class CloseFehler(RuntimeError):
    """Close hat eine Anfrage abgelehnt."""


class Close:
    def __init__(self, schluessel: str):
        token = base64.b64encode(f"{schluessel}:".encode()).decode()
        self._kopf = {"Authorization": f"Basic {token}", "Content-Type": "application/json", "User-Agent": "crm-bauplan"}

    def anfrage(self, methode: str, pfad: str, daten: dict | None = None, **parameter: int) -> dict:
        url = API + pfad.strip("/") + "/" + (f"?{urllib.parse.urlencode(parameter)}" if parameter else "")
        inhalt = json.dumps(daten).encode() if daten is not None else None
        for versuch in range(1, VERSUCHE + 1):
            anfrage = urllib.request.Request(url, data=inhalt, method=methode, headers=self._kopf)
            try:
                with urllib.request.urlopen(anfrage, timeout=60) as antwort:
                    return json.loads(antwort.read() or b"{}")
            except urllib.error.HTTPError as fehler:
                with fehler:
                    text = fehler.read().decode(errors="replace")[:400]
                nochmal = fehler.code == 429 or (methode == "GET" and fehler.code in KURZ_WEG)
                if not nochmal or versuch == VERSUCHE:
                    raise CloseFehler(f"{methode} {pfad}: HTTP {fehler.code} {text}") from None
                time.sleep(_wartezeit(fehler.headers.get("Retry-After")))
            except json.JSONDecodeError:
                raise CloseFehler(f"{methode} {pfad}: Die Antwort von Close war nicht lesbar.") from None
            except (OSError, http.client.HTTPException) as fehler:
                # Nach einem Netzfehler ist offen, ob Close die Anfrage schon ausgeführt hat.
                if methode != "GET" or versuch == VERSUCHE:
                    grund = getattr(fehler, "reason", None) or fehler or type(fehler).__name__
                    raise CloseFehler(f"{methode} {pfad}: keine Verbindung ({grund})") from None
                time.sleep(2 * versuch)
        raise CloseFehler(f"{methode} {pfad}: zu viele Versuche")

    def liste(self, pfad: str) -> list[dict]:
        alle: list[dict] = []
        while True:
            seite = self.anfrage("GET", pfad, _limit=SEITE, _skip=len(alle))
            if not isinstance(seite, dict) or "data" not in seite:
                raise CloseFehler(f"GET {pfad}: Close hat keine Liste geschickt.")
            alle = [*alle, *seite["data"]]
            if not seite.get("has_more") or not seite["data"]:
                return alle

    def anlegen(self, pfad: str, daten: dict) -> dict:
        return self.anfrage("POST", pfad, daten)


def _wartezeit(kopf: str | None) -> float:
    try:
        return min(max(float(kopf or 2), 1.0), WARTEN_HOECHSTENS)
    except ValueError:
        return 2.0


def baue(close: Close, plan: dict, schreiben: bool, sage: Callable[[str], None] = print) -> int:
    """Legt alles Fehlende an und gibt die Zahl der (geplanten) Änderungen zurück."""
    neu = 0

    def schritt(art: str, name: str, pfad: str, daten: dict) -> str:
        nonlocal neu
        neu += 1
        sage(f"  {'angelegt' if schreiben else 'fehlt'}: {art} {name}")
        return close.anlegen(pfad, daten)["id"] if schreiben else f"<{name}>"

    sage("\nLead-Status")
    status = {s["label"]: s["id"] for s in close.liste("status/lead")}
    fremd = [name for name in status if name not in plan["status"]]
    for name in plan["status"]:
        if name not in status:
            status[name] = schritt("Status", name, "status/lead", {"label": name})
    if fremd:
        sage(f"  Schon da und nicht im Plan: {', '.join(fremd)}. Bitte selbst prüfen, das Skript löscht nichts.")

    sage("\nFelder am Lead")
    felder = {f["name"]: f["id"] for f in close.liste("custom_field/lead")}
    for feld in plan["lead_felder"]:
        if feld["name"] not in felder:
            felder[feld["name"]] = schritt("Feld", feld["name"], "custom_field/lead", feld)

    sage("\nFormulare")
    formulare = {f["name"]: f["id"] for f in close.liste("custom_activity")}
    formular_felder = {(f.get("custom_activity_type_id"), f["name"]) for f in close.liste("custom_field/activity")}
    for formular in plan["formulare"]:
        name = formular["name"]
        if name not in formulare:
            kopf = {"name": name, "description": formular["description"]}
            formulare[name] = schritt("Formular", name, "custom_activity", kopf)
        for feld in formular["felder"]:
            if (formulare[name], feld["name"]) not in formular_felder:
                daten = {**feld, "custom_activity_type_id": formulare[name], "required": feld.get("required", False)}
                schritt("Frage", feld["name"], "custom_field/activity", daten)

    sage("\nAnsichten")
    ansichten = {a["name"] for a in close.liste("saved_search")}
    # Die neueste Ansicht steht oben, deshalb wird von unten nach oben angelegt.
    for ansicht in reversed(alle_ansichten(status, felder)):
        if ansicht["name"] not in ansichten:
            schritt("Ansicht", ansicht["name"], "saved_search", ansicht)
            if schreiben:
                time.sleep(PAUSE_ANSICHTEN)
    return neu


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bauen", action="store_true", help="wirklich anlegen")
    schreiben = parser.parse_args().bauen
    schluessel = os.environ.get("CLOSE_API_KEY", "").strip()
    if not schluessel:
        print("CLOSE_API_KEY fehlt. In Close unter Settings, Developer, API Keys anlegen.", file=sys.stderr)
        return 2
    try:
        neu = baue(Close(schluessel), json.loads(PLAN.read_text(encoding="utf-8")), schreiben)
    except (CloseFehler, KeyboardInterrupt) as fehler:
        print(f"\nAbgebrochen. {fehler}\nWas schon angelegt ist, bleibt. Du kannst das Skript einfach nochmal starten.", file=sys.stderr)
        return 1
    if not neu:
        print("\nAlles da, nichts zu tun.")
    elif schreiben:
        print(f"\nFertig, {neu} Sachen angelegt.")
    else:
        print(f"\n{neu} Sachen fehlen. Noch ist nichts passiert. Zum Anlegen: python3 bauen.py --bauen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
