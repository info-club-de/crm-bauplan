"""Die Smart Views: wer heute angerufen wird und wo etwas liegen bleibt."""
from __future__ import annotations

TAGE = 5
ABSTAND_STUNDEN = 4
NULL = {"years": 0, "months": 0, "weeks": 0, "days": 0, "hours": 0, "minutes": 0, "seconds": 0}
HEUTE_START = {"type": "start_end_of_predefined_relative_period", "range": "today", "which": "start"}
HEUTE_ENDE = {**HEUTE_START, "which": "end"}


def und(*teile: dict) -> dict:
    return {"type": "and", "negate": False, "queries": list(teile)}


def oder(*teile: dict) -> dict:
    return {"type": "or", "negate": False, "queries": list(teile)}


def nicht(teil: dict) -> dict:
    return {**teil, "negate": True}


def vor(**zeit: int) -> dict:
    """Zeitpunkt in der Vergangenheit, zum Beispiel vor(hours=4)."""
    return {"type": "offset", "direction": "past", "moment": {"type": "now"}, "which_day_end": "start", "offset": {**NULL, **zeit}}


def _wo(feld: dict, bedingung: dict) -> dict:
    return {"type": "field_condition", "negate": False, "field": feld, "condition": bedingung}


def _feld(name: str) -> dict:
    return {"type": "regular_field", "object_type": "lead", "field_name": name}


def _eigenes(feld_id: str) -> dict:
    return {"type": "custom_field", "custom_field_id": feld_id}


def zahl(name: str, **grenzen: float) -> dict:
    return _wo(_feld(name), {"type": "number_range", **{k: float(v) for k, v in grenzen.items()}})


def zeit(feld: dict, ab: dict | None = None, bis: dict | None = None) -> dict:
    return _wo(feld, {"type": "moment_range", "on_or_after": ab, "before": bis})


def hat_status(*ids: str) -> dict:
    return _wo(_feld("status_id"), {"type": "reference", "reference_type": "status.lead", "object_ids": list(ids)})


def gefuellt(feld_id: str) -> dict:
    return _wo(_eigenes(feld_id), {"type": "exists"})


def ansicht(name: str, beschreibung: str, *bedingungen: dict, sortiert: str = "date_created", richtung: str = "desc") -> dict:
    frage = {"type": "and", "negate": False, "queries": [{"type": "object_type", "object_type": "lead", "negate": False}, und(*bedingungen)]}
    return {"name": name, "type": "lead", "is_shared": True, "description": beschreibung,
            "s_query": {"query": frage, "results_limit": None, "sort": [{"direction": richtung, "field": _feld(sortiert)}]}}


def anruf_tag(tag: int, *grund: dict) -> dict:
    """Zwei Versuche pro Tag: der erste, sobald ein neuer Tag beginnt, der zweite nach vier Stunden Abstand."""
    letzter = _feld("last_outgoing_call_date")
    zweiter = und(zahl("num_outgoing_calls", gte=2 * tag - 1, lt=2 * tag), zeit(letzter, bis=vor(hours=ABSTAND_STUNDEN)))
    if tag == 1:
        return ansicht("02 Tag 1, zweiter Versuch", "Heute schon einmal angerufen, vier Stunden sind vorbei.", *grund, zweiter)
    erster = und(zahl("num_outgoing_calls", gte=2 * tag - 2, lt=2 * tag - 1), zeit(letzter, bis=HEUTE_START))
    return ansicht(f"0{tag + 1} Tag {tag}", "Zwei Versuche am Tag, mindestens vier Stunden Abstand.", *grund, oder(erster, zweiter))


def alle_ansichten(status: dict[str, str], felder: dict[str, str]) -> list[dict]:
    """In der Reihenfolge, in der sie in der Seitenleiste stehen sollen."""
    anrufbar = (hat_status(status["Neu"], status["In Kontakt"]), zahl("num_phone_numbers", gt=0), nicht(gefuellt(felder["Nicht anrufen"])))
    follow_up, call = _eigenes(felder["Follow-up am"]), _eigenes(felder["Call am"])
    return [
        ansicht("01 Neu, sofort anrufen", "Noch nie angerufen. Der neueste Lead steht oben.", *anrufbar, zahl("num_outgoing_calls", lt=1)),
        *[anruf_tag(tag, *anrufbar) for tag in range(1, TAGE + 1)],
        ansicht("10 Calls heute", "Alle Calls von heute. Vorher das Formular lesen.",
                hat_status(status["Call gebucht"]), zeit(call, HEUTE_START, HEUTE_ENDE)),
        ansicht("11 Follow-up fällig", "Follow-ups bis heute, auch die verpassten.",
                hat_status(status["Follow-up"]), zeit(follow_up, bis=HEUTE_ENDE)),
        ansicht("12 Nicht erschienen", "Heute noch anrufen, danach läuft die Sequenz.", hat_status(status["Nicht erschienen"])),
        ansicht("13 Abgesagt", "Nach einem neuen Termin fragen.", hat_status(status["Abgesagt"])),
        ansicht("20 Liegen geblieben", "Vor über einer Stunde reingekommen und noch nie angerufen.",
                *anrufbar, zahl("num_outgoing_calls", lt=1), zeit(_feld("date_created"), bis=vor(hours=1)), richtung="asc"),
        ansicht("21 Call war, Ergebnis fehlt", "Der Termin ist vorbei, der Status steht noch auf gebucht.",
                hat_status(status["Call gebucht"]), zeit(call, bis=HEUTE_START)),
        ansicht("22 Follow-up ohne Datum", "Keiner weiß, wann es hier weitergeht.",
                hat_status(status["Follow-up"]), nicht(gefuellt(felder["Follow-up am"]))),
        ansicht("23 Keine Telefonnummer", "Per Mail oder DM nach der Nummer fragen.",
                hat_status(status["Neu"], status["In Kontakt"]), zahl("num_phone_numbers", lt=1)),
    ]
