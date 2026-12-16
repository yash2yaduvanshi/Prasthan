"""Official contacts in India and at Indian missions abroad."""
from __future__ import annotations

import json

from .config import DATA

_missions = json.loads((DATA / "missions.json").read_text(encoding="utf-8"))

HELPLINES = [
    {"name": {"en": "Government helpline for Indians going abroad (PBSK), 24 hours", "hi": "विदेश जाने वाले भारतीयों की सरकारी हेल्पलाइन (PBSK), 24 घंटे"},
     "phone": "1800 11 3090", "tel": "1800113090", "note": {"en": "Free from India", "hi": "भारत से मुफ़्त"}},
    {"name": {"en": "Same helpline, from abroad", "hi": "यही हेल्पलाइन, विदेश से"},
     "phone": "+91 11 2688 5021", "tel": "+911126885021", "note": {"en": "Call charges apply", "hi": "कॉल का ख़र्च लगेगा"}},
    {"name": {"en": "Same helpline, on WhatsApp", "hi": "यही हेल्पलाइन, WhatsApp पर"},
     "phone": "+91 74283 21144", "tel": "+917428321144", "note": {"en": "Email helpline@mea.gov.in", "hi": "ईमेल helpline@mea.gov.in"}},
    {"name": {"en": "Cybercrime helpline, if money was sent", "hi": "साइबर अपराध हेल्पलाइन, अगर पैसे भेज दिए हैं"},
     "phone": "1930", "tel": "1930", "note": {"en": "Or report at cybercrime.gov.in", "hi": "या cybercrime.gov.in पर शिकायत करें"}},
]
HELPLINE_SOURCE = {"title": "Ministry of External Affairs, overview of overseas employment work", "date": "2026-04-21",
                   "url": "https://www.mea.gov.in/images/pdf/01-Overview-of-work-of-Overseas-Employment-21-04-2026.pdf"}


def contacts_for(countries: list[str]) -> dict:
    order = {c: i for i, c in enumerate(countries)}
    missions = sorted((m for m in _missions["missions"] if m["country"] in order),
                      key=lambda m: (order[m["country"]], not m["post"].startswith(("EoI", "HCI"))))
    return {"helplines": HELPLINES, "helpline_source": HELPLINE_SOURCE, "missions": missions,
            "mission_source": {"title": _missions["source"], "url": _missions["source_url"], "date": _missions["checked"]}}
