"""Turn an offer, as text, into a small set of claims that can be checked.

Runs offline with no AI service. Every claim keeps the words it came from, so people can see why the
app believes the offer says something, and correct it.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .places import COUNTRIES, find_places
from .registry import registry

Visa = Literal["tourist", "work", ""]
Payment = Literal["cash", "upi", "bank"]


class Claims(BaseModel):
    agent_name: str = Field("", max_length=160)
    licence: str = Field("", max_length=80)
    employer: str = Field("", max_length=160)
    job_title: str = Field("", max_length=120)
    country: str = Field("", max_length=60)
    route: list[str] = Field(default_factory=list, max_length=20)
    land_crossing: bool = False
    visa: Visa = ""
    fee_total: int | None = Field(None, ge=0, le=100_000_000)
    fee_converted: bool = False  # worked out from a foreign currency, so it is a lower limit
    fee_items: list[str] = Field(default_factory=list, max_length=10)
    payment: list[Payment] = Field(default_factory=list, max_length=3)
    emails: list[str] = Field(default_factory=list, max_length=10)
    phones: list[str] = Field(default_factory=list, max_length=10)
    domains: list[str] = Field(default_factory=list, max_length=10)
    cin: str = Field("", max_length=30)
    asks_to_hide_purpose: bool = False
    asks_for_passport: bool = False
    pressure: bool = False
    no_interview: bool = False
    contract_mentioned: bool = False
    evidence: dict[str, str] = Field(default_factory=dict)

    @field_validator("country")
    @classmethod
    def known_country(cls, value: str) -> str:
        return value if value in COUNTRIES else ""


# --- patterns ---------------------------------------------------------------------------------

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
_URL = re.compile(r"(?:https?://|www\.)([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)", re.I)
_PHONE = re.compile(r"(?<![\d/₹,.])(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{2,5}\)?[\s\-]?){2,4}\d{2,5}(?![\d/])")
_RC = re.compile(r"(?<![\w/])B?[\-\s]?\d{2,6}\s?/\s?[A-Z]{2,10}\s?/\s?[A-Z ]{2,10}\s?/\s?[\dA-Z+]{2,9}(?:\s?/\s?[\dA-Z]+){1,5}", re.I)
_RAID = re.compile(r"\bRA[\s\-]?(?:ID|No\.?|Number)?[\s:.\-]*(\d{1,8})\b")
_LICENCE_LABEL = re.compile(
    r"(?:licen[cs]e|registration|regn?|lic)\.?\s*(?:no|number|#)?\.?\s*[:\-]?\s*([A-Z0-9][A-Z0-9/+\-]{4,40})", re.I)
_CIN = re.compile(r"\b([LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6})\b")
_CIN_LABEL = re.compile(r"\bCIN\b\s*(?:no\.?|number)?\s*[:\-]?\s*([A-Z0-9]{8,25})", re.I)

_AGENT_WORD = (r"Overseas|Manpower|Consultan(?:t|ts|cy|cies)|Placements?|Recruit(?:ers?|ment|ments|ing)|Travels|Tours|"
               r"International|Immigration|Enterprises?|Careers?|Staffing|Bureau|Agency|Associates|Human Resources?|HR")
_EMPLOYER_WORD = (r"Technolog(?:y|ies)|Tech|Group|Holdings?|Hotels?|Hospital|Construction|Industries|Digital|Media|"
                  r"Solutions|Logistics|Contracting|Trading|Engineering|Resorts?|Systems|Software")
_LEGAL = r"(?:\s+(?:Pvt\.?|Private|Co\.?,?|Company|Corporation|Nigam))*(?:\s+(?:Ltd\.?|Limited|LLP|LLC|Inc\.?|W\.?L\.?L\.?|FZE|FZCO))?"
_CAP = r"[A-Z][A-Za-z0-9&'.\-]*"
_AGENT = re.compile(rf"\b((?:{_CAP}[ ]+){{1,5}}?(?:{_AGENT_WORD})(?:[ ]+(?:{_AGENT_WORD}|Services?))*{_LEGAL})(?![a-z])")
_EMPLOYER = re.compile(rf"\b((?:{_CAP}[ ]+){{1,5}}?(?:{_EMPLOYER_WORD})(?:[ ]+(?:{_EMPLOYER_WORD}|Services?))*{_LEGAL})(?![a-z])")
_LABELLED = {
    "agent_name": re.compile(r"(?im)(?:^|[.।!]\s)\W*(?:recruiting agent|recruitment agency|agent|agency|consultancy|एजेंसी|एजेंट)(?:\s+name)?\s*[:\-–]\s*(.+)$"),
    "employer": re.compile(r"(?im)^\W*(?:employer|company|client|hotel|कंपनी)(?:\s+name)?\s*[:\-–]\s*(.+)$"),
    "job_title": re.compile(r"(?im)^\W*(?:position|post|designation|job(?:\s+(?:title|role|profile))?|role|vacancy|पद|नौकरी)\s*[:\-–]\s*(.+)$"),
}
_JOB = re.compile(
    r"\b((?:digital\s+)?(?:sales\s*(?:and|&)\s*)?marketing\s+executives?|digital\s+marketing|customer\s+(?:support|service|care)(?:\s+(?:executive|agent|representative|associate))?s?"
    r"|data\s+entry(?:\s+operators?)?|typing\s+(?:job|work|operators?)|chat\s+(?:support|operators?|agents?)|tele\s?callers?|crypto\w*\s+\w+|"
    r"call\s+cent(?:er|re)\s*(?:executive|agent|job)?s?|social\s+media\s+(?:executive|manager|operator)s?|online\s+(?:gaming|game)\s+\w+|"
    r"(?:staff\s+|registered\s+)?nurses?|electricians?|plumbers?|welders?|masons?|carpenters?|drivers?|cooks?|chefs?|waiters?|housekeeping(?:\s+staff)?|"
    r"security\s+guards?|caregivers?|software\s+(?:engineer|developer)s?|warehouse\s+\w+|factory\s+workers?|helpers?|technicians?|steel\s+fixers?)\b", re.I)
_JOB_HI = re.compile(r"(डाटा एंट्री|डेटा एंट्री|कस्टमर सपोर्ट|कॉल सेंटर|टेलीकॉलर|डिजिटल मार्केटिंग|टाइपिंग|इलेक्ट्रीशियन|ड्राइवर|नर्स|वेल्डर|रसोइया|प्लंबर|सिक्योरिटी गार्ड)")

_AMOUNT = re.compile(
    r"(?:(?P<cur>₹|rs\.?|inr|रु\.?|रुपये|\$|usd|aed|sar|thb|omr|qar|kwd|bhd|myr|sgd|€|euro?|£|gbp)\s*)?"
    r"(?P<num>\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(?P<unit>k\b|thousand|hazaa?r|hajaa?r|lakhs?|lacs?|हजार|हज़ार|लाख)?"
    r"(?:\s+(?P<extra>\d{1,2})\s*(?:k\b|thousand|hazaa?r|hajaa?r|हजार|हज़ार))?"  # "1 lakh 10 thousand"
    r"\s*(?P<post>/-|rs\b|rupees|inr|रुपये|रुपए|रु|usd|aed|sar|thb|baht|dirhams?|riyals?|dollars?|euros?|pounds?)?", re.I)
# Rupees per unit, set below real exchange rates on purpose, so a converted fee is always "at least".
_FLOOR_RATES = {"$": 80, "usd": 80, "dollar": 80, "€": 85, "eur": 85, "euro": 85, "£": 100, "gbp": 100, "pound": 100,
                "aed": 21, "dirham": 21, "sar": 21, "riyal": 21, "qar": 21, "omr": 200, "kwd": 250, "bhd": 200,
                "myr": 17, "sgd": 60, "thb": 2, "baht": 2}
_FEE_WORD = re.compile(
    r"\b(fees?|charges?|pay(?:ment)?|deposit|advance|token|processing|registration|bhejo|bhej|jama|dena|transfer|cost|amount to be paid|balance|security|expenses?|(?:agent|agency|office|our)\s+commission)\b"
    r"|शुल्क|फीस|जमा|भुगतान|भेजें|भेजो|एडवांस|चार्ज|देना|देने", re.I)
_GIVE = re.compile(r"\s*(?:rs\.?\s*|rupees\s*|rupaye\s*)?(?:de\s?do|do|dena|dedo|bhejo|lagega|lagenge)\b", re.I)  # "30 hazar do"
_PAY_WORD = re.compile(
    r"\b(salary|salaries|per month|monthly|p\.?m\.?|/\s?month|stipend|wages?|earn|income|ctc|package|basic|overtime|tankhwah|mahina|mahine|insurance|sum assured|bonus|allowance)\b"
    r"|वेतन|सैलरी|महीना|महीने|प्रति माह|तनख्वाह|कमाई", re.I)


def _cost_of(thing: str, hindi: str) -> re.Pattern:
    """The thing as a cost ("visa charges", "including ticket"), not just a mention ("after visa")."""
    cost = r"(?:fees?|charges?|costs?|expenses?|kharcha|money)"
    return re.compile(rf"\b(?:{thing})\s+(?:processing\s+|stamping\s+)?{cost}\b"
                      rf"|\b(?:{cost}\s+(?:of|for)|including|includes|incl\.?|for|plus|\+|&|and)\s+(?:the\s+|your\s+)?(?:{thing})\b(?!\s+(?:provided|free))"
                      rf"|(?:{hindi})\s*(?:का|की|के)?\s*(?:फीस|फ़ीस|चार्ज|शुल्क|खर्च|ख़र्च|पैसे)", re.I)


_FEE_KIND = {
    "visa": _cost_of(r"visa", r"वीज़ा|वीजा"),
    "medical": _cost_of(r"medical(?:\s+(?:test|check-?up))?", r"मेडिकल"),
    "ticket": _cost_of(r"(?:air\s?|flight\s)?tickets?|airfare", r"टिकट"),
    "training": re.compile(r"\btraining\b|ट्रेनिंग", re.I),
    "deposit": re.compile(r"\b(refundable|deposit|security)\b|डिपॉजिट", re.I),
    "registration": re.compile(r"\bregistration\b|रजिस्ट्रेशन", re.I),
    "service": re.compile(r"\bservice charges?\b|सर्विस चार्ज", re.I),
}
_NO_FEE = re.compile(r"\b(no|zero|without any|free of)\s+(?:\w+\s+){0,3}(fees?|charges?|cost|payment)\b|कोई (?:शुल्क|फीस|चार्ज) नहीं", re.I)

_TOURIST = re.compile(r"\b(tourist|visit(?:or)?|tour)\s+(?:type\s+|e-?)?visa\b|\bvisa\s+(?:is\s+|type\s+)?tourist\b|\bvisa[\s\-]*(?:on[\s\-]*arrival|free)\b|\bVOA\b|टूरिस्ट (?:वीज़ा|वीजा)|विज़िट (?:वीज़ा|वीजा)|वीज़ा ऑन अराइवल", re.I)
_WORK_VISA = re.compile(r"\b(work|employment|working|business)\s+(?:visa|permit)\b|वर्क (?:वीज़ा|वीजा|परमिट)", re.I)
_NOT = re.compile(r"(\b(?:not|never|no|don't|do not|isn't|cannot|can't|avoid)\b|नहीं|मत)[^.,;!?\n।]{0,30}$", re.I)
_TRAVEL = re.compile(r"\b(flight|fly|route|via|transit|onward|then|reach|arrive|arrival|land|pick\s?up|travel|ticket|airport|se|jaana)\b|फ्लाइट|रास्ते|पहुंच|पहुँच|एयरपोर्ट|फिर", re.I)
_CROSSING = re.compile(r"\b(border|cross(?:ing)?|river|boat|by\s+(?:road|car|bus|van)|car\s+(?:will|se)|taxi)\b|बॉर्डर|सीमा|नाव|नदी|गाड़ी|कार से", re.I)
_HIDE = re.compile(
    r"\b(?:say|tell|inform|bolna|bolo|batana)\b[^.!?\n।]{0,60}\b(?:tourist|tourism|holiday|vacation|ghoomne|ghumne|visit)\b"
    r"|\b(?:tourist|holiday|ghoomne|ghumne)\b[^.!?\n।]{0,40}\b(?:bolna|bolo|batana|kehna)\b"
    r"|\b(?:don'?t|do not|never|mat)\b[^.!?\n।]{0,40}\b(?:tell|mention|disclose|inform|batana|bolna)\b[^.!?\n।]{0,50}\b(?:job|work|immigration|anyone|family|embassy|kaam)\b"
    r"|(?:इमिग्रेशन|एयरपोर्ट)[^.!?\n।]{0,50}(?:घूमने|टूरिस्ट)|(?:घूमने|टूरिस्ट)[^.!?\n।]{0,40}(?:बोलना|बताना|कहना)", re.I)
_PASSPORT = re.compile(
    r"\b(?:submit|deposit|hand\s?over|surrender|keep|hold|collect|courier|send|jama)\b[^.!?\n।]{0,40}\b(?:original\s+)?passports?\b(?!\s+(?:copy|scan|photo|size))"
    r"|\boriginal\s+passports?\b|पासपोर्ट[^.!?\n।]{0,25}(?:जमा|दे दें|रख)", re.I)
_COPY = re.compile(r"passport\s+(?:copy|scan|photo|size|xerox)|(?:copy|scan|photo)\s+of\s+(?:your\s+)?passport", re.I)
_PRESSURE = re.compile(
    r"\b(urgent(?:ly)?|immediate(?:ly)?|last\s+(?:day|date|few|\d+)|only\s+\d+\s+(?:seats?|hours?|vacanc\w+|left)|limited\s+seats?|today\s+only|"
    r"within\s+\d+\s+hours?|by\s+(?:today|tonight|tomorrow)|hurry|jaldi|aaj hi|same\s+day)\b|तुरंत|आज ही|जल्दी|सीमित सीट", re.I)
_NO_INTERVIEW = re.compile(r"\b(?:no|without|direct)\s+(?:any\s+)?(?:interview|joining)\b|\bdirect\s+(?:selection|joining)\b|बिना इंटरव्यू|इंटरव्यू नहीं", re.I)
_CONTRACT = re.compile(r"\b(employment\s+contract|contract|agreement)\b|अनुबंध|कॉन्ट्रैक्ट", re.I)
_PAYMENT = {
    "cash": re.compile(r"\b(?:in|by|only)?\s*cash\b(?!\s?back)|नकद|कैश", re.I),
    "upi": re.compile(r"\b(?:upi|gpay|google\s?pay|phone\s?pe|paytm)\b|\b[\w.\-]{3,}@(?:ok\w+|ybl|paytm|upi|ibl|axl|apl)\b|यूपीआई|फोनपे|गूगल पे", re.I),
    "bank": re.compile(r"\b(?:neft|rtgs|imps|bank\s+transfer|bank\s+account|a/c\s+no|demand\s+draft|bank\s+draft)\b|बैंक", re.I),
}
_WORK_AT = re.compile(r"\b(?:jobs?|work(?:ing)?|vacanc(?:y|ies)|position|hiring|location|posting|place of work|kaam|naukri|opening|duty)\b|नौकरी|काम|स्थान", re.I)


def _snippet(text: str, start: int, end: int, pad: int = 45) -> str:
    left, right = max(0, start - pad), min(len(text), end + pad)
    if left and (gap := re.search(r"\s", text[left:start])):  # start and stop on whole words
        left += gap.end()
    if right < len(text) and (gap := re.search(r"\s\S*$", text[end:right])):
        right = end + gap.start()
    piece = re.sub(r"\s+", " ", text[left:right]).strip()
    return ("…" if left else "") + piece + ("…" if right < len(text) else "")


def _clean_name(value: str) -> str:
    value = re.split(r"[,;|(\n]|\.\s+(?!Ltd|Pvt|Co\b|LLP)|\s[-–]\s|\b(?:License|Licence|Reg|RC|CIN)\b", value)[0]
    return re.sub(r"\s+", " ", value).strip(" .:*_-")


def _affirmed(pattern: re.Pattern, text: str) -> re.Match | None:
    """First match that is not negated just before it, as in "not a tourist visa"."""
    for match in pattern.finditer(text):
        if not _NOT.search(text[:match.start()]):
            return match
    return None


def _to_rupees(match: re.Match) -> int:
    value = float(match["num"].replace(",", ""))
    unit = (match["unit"] or "").lower()
    if unit in ("k", "thousand", "हजार", "हज़ार") or unit.startswith(("haz", "haj")):
        value *= 1_000
    elif unit:
        value *= 100_000
    return round(value) + int(match["extra"] or 0) * 1_000


def _fees(text: str) -> tuple[int | None, list[str], str, bool]:
    """Money the worker is asked to pay, told apart from salary by the nearest describing word."""
    found: list[tuple[int, bool, bool, str]] = []  # rupees, is a total, was converted, quote
    kinds: list[str] = []
    for m in _AMOUNT.finditer(text):
        marks = [x for x in (m["cur"], m["post"]) if x]
        if not marks and not m["unit"]:
            # "visa charges 12,000": no currency sign, but written straight after a fee word.
            lead = text[max(0, m.start() - 14):m.start()]
            if "," not in m["num"] or not (_FEE_WORD.search(lead) or re.search(r"\btotal\b|कुल", lead, re.I) or any(p.search(lead) for p in _FEE_KIND.values())):
                continue
        rate = next((r for x in marks if (r := _FLOOR_RATES.get(x.lower()) or _FLOOR_RATES.get(x.lower().rstrip("s")))), 1)
        amount = _to_rupees(m) * rate
        if amount < 100:
            continue
        line_start = max(text.rfind("\n", 0, m.start()), text.rfind(". ", 0, m.start()), text.rfind("।", 0, m.start())) + 1
        ends = [e for e in (text.find("\n", m.end()), text.find(". ", m.end()), text.find("।", m.end())) if e != -1]
        line_end = min(ends) if ends else len(text)
        a, b = max(line_start, m.start() - 70), min(line_end, m.end() + 45)
        before, after = text[a:m.start()], text[m.end():b]

        def gap(pattern: re.Pattern, before: str = before, after: str = after) -> int:
            behind = [len(before) - x.end() for x in pattern.finditer(before)]
            ahead = [x.start() for x in pattern.finditer(after)]
            return min(behind + ahead, default=999)

        fee_gap = min(gap(_FEE_WORD), 0 if _GIVE.match(after) else 999)
        for pattern in _FEE_KIND.values():
            fee_gap = min(fee_gap, gap(pattern))
        if fee_gap == 999 or gap(_PAY_WORD) <= fee_gap:
            continue
        window = text[a:b]
        kinds += [k for k, p in _FEE_KIND.items() if gap(p) <= 40 and k not in kinds]
        is_total = bool(re.search(r"\b(total|full amount|all inclusive|package cost|total expenses?|kul)\b|कुल", window, re.I))
        found.append((amount, is_total, rate != 1, _snippet(text, m.start(), m.end())))
    if not found:
        return (0, [], "", False) if _NO_FEE.search(text) else (None, [], "", False)
    totals = [f for f in found if f[1]]
    if totals:
        best = max(totals)
        return best[0], kinds, best[3], best[2]
    unique = {f[0]: f for f in found}
    return sum(unique), kinds, max(found)[3], any(f[2] for f in found)


def _people(text: str, claims: Claims) -> None:
    for name in ("agent_name", "employer", "job_title"):
        m = _LABELLED[name].search(text)
        if m and (value := _clean_name(m.group(1))):
            setattr(claims, name, value[:118])
            claims.evidence[name] = _snippet(text, m.start(1), m.start(1) + len(value), 20)
    if not claims.agent_name:
        options = [(m, _clean_name(m.group(1))) for m in _AGENT.finditer(text)]
        options = [(m, n) for m, n in options if n.lower() != claims.employer.lower()]
        # A name that is on the official list beats one that only looks like an agency.
        options.sort(key=lambda o: (not registry().by_name(o[1]), o[0].start()))
        if options:
            m, claims.agent_name = options[0]
            claims.evidence["agent_name"] = _snippet(text, m.start(), m.end())
    if not claims.employer:
        for m in _EMPLOYER.finditer(text):
            name = _clean_name(m.group(1))
            if name.lower() not in claims.agent_name.lower() and claims.agent_name.lower() not in name.lower() or not claims.agent_name:
                claims.employer = name
                claims.evidence["employer"] = _snippet(text, m.start(), m.end())
                break
    if not claims.job_title and (m := _JOB.search(text) or _JOB_HI.search(text)):
        claims.job_title = re.sub(r"\s+", " ", m.group(1)).strip()
        claims.evidence["job_title"] = _snippet(text, m.start(), m.end())


def _journey(text: str, claims: Claims) -> None:
    places = find_places(text)
    abroad = [p for p in places if p.country != "India"]
    if not abroad:
        return

    def closeness(place) -> int:
        before = text[max(0, place.start - 60):place.start]
        hits = [len(before) - m.end() for m in _WORK_AT.finditer(before)]
        after = text[place.end:place.end + 25]
        hits += [m.start() + 5 for m in _WORK_AT.finditer(after)]
        return min(hits, default=999)

    job = min(abroad, key=lambda p: (closeness(p), p.start))
    claims.country = job.country
    claims.evidence["country"] = _snippet(text, job.start, job.end)
    route = []
    for place in places:
        around = text[max(0, place.start - 60):place.end + 60]
        if place.country == job.country or _TRAVEL.search(around) or _CROSSING.search(around):
            route.append(place)
    # A bare country adds nothing once one of its cities is listed.
    with_city = {p.country for p in route if p.is_city}
    claims.route = [p.name for p in route if p.is_city or p.country not in with_city][:20]
    if (m := _affirmed(_CROSSING, text)) and len({p.country for p in route if p.country != "India"}) + \
            sum(p.name in ("Mae Sot", "Poipet", "Golden Triangle SEZ", "Myawaddy") for p in route) > 1:
        claims.land_crossing = True
        claims.evidence["route"] = _snippet(text, m.start(), m.end(), 60)


def read_claims(text: str) -> Claims:
    claims = Claims()
    _people(text, claims)
    _journey(text, claims)

    if m := _RC.search(text):
        claims.licence = re.sub(r"\s", "", m.group(0))
    elif m := _RAID.search(text):
        claims.licence = "RA" + m.group(1)
    elif (m := _LICENCE_LABEL.search(text)) and re.search(r"\d{3}", m.group(1)) and not _CIN.match(m.group(1)):
        claims.licence = m.group(1)
    if claims.licence:
        claims.evidence["licence"] = _snippet(text, m.start(), m.end(), 25)
    if m := _CIN.search(text) or _CIN_LABEL.search(text):
        claims.cin = m.group(1).upper()
        claims.evidence["cin"] = _snippet(text, m.start(), m.end(), 20)

    claims.emails = list(dict.fromkeys(e.lower().rstrip(".") for e in _EMAIL.findall(text)))[:10]
    hosts = [e.split("@")[1] for e in claims.emails] + [h.lower() for h in _URL.findall(text)]
    claims.domains = list(dict.fromkeys(re.sub(r"^www\.", "", h) for h in hosts))[:10]
    without = _URL.sub(" ", _EMAIL.sub(" ", _RC.sub(" ", _CIN.sub(" ", text))))
    phones = []
    for m in _PHONE.finditer(without):
        number = re.sub(r"\D", "", m.group(0))
        if 10 <= len(number) <= 14 and not re.match(r"\d{1,3},\d", m.group(0)):
            phones.append(("+" if m.group(0).strip().startswith("+") else "") + number)
    claims.phones = list(dict.fromkeys(phones))[:10]

    claims.fee_total, claims.fee_items, quote, claims.fee_converted = _fees(text)
    if quote:
        claims.evidence["fee_total"] = quote
    if claims.fee_total != 0:
        claims.payment = [k for k, p in _PAYMENT.items() if _affirmed(p, text)]

    if m := _affirmed(_TOURIST, text):
        claims.visa, claims.evidence["visa"] = "tourist", _snippet(text, m.start(), m.end())
    elif m := _affirmed(_WORK_VISA, text):
        claims.visa, claims.evidence["visa"] = "work", _snippet(text, m.start(), m.end())

    for name, pattern in (("asks_to_hide_purpose", _HIDE), ("pressure", _PRESSURE), ("no_interview", _NO_INTERVIEW),
                          ("contract_mentioned", _CONTRACT)):
        if m := pattern.search(text):
            setattr(claims, name, True)
            claims.evidence[name] = _snippet(text, m.start(), m.end(), 30)
    if (m := _affirmed(_PASSPORT, text)) and not _COPY.search(text[max(0, m.start() - 10):m.end() + 12]):
        claims.asks_for_passport = True
        claims.evidence["asks_for_passport"] = _snippet(text, m.start(), m.end(), 30)
    return claims
