"""Draft a complaint the person can edit and send. The app never sends it."""
from __future__ import annotations

import datetime as dt
import re

from pydantic import BaseModel, Field

from .checks import _rs, build_report
from .extraction import Claims


class ComplaintRequest(BaseModel):
    claims: Claims
    name: str = Field("", max_length=80)
    phone: str = Field("", max_length=20)
    paid_amount: int | None = Field(None, ge=0, le=100_000_000)
    paid_on: dt.date | None = None
    what_happened: str = Field("", max_length=1500)


def _rows(pairs: list[tuple[str, str]]) -> str:
    return "\n".join(f"- {label}: {value}" for label, value in pairs if value)


def _letter(parts: list[str]) -> str:
    """Join the parts and collapse the gaps that empty sections leave."""
    return re.sub(r"\n{3,}", "\n\n", "\n".join(parts))


def draft(req: ComplaintRequest) -> dict[str, str]:
    c = req.claims
    issues = [f for f in build_report(c).findings if f.status in ("contradicted", "warning")]
    contacts = ", ".join([*c.phones, *c.emails, *[d for d in c.domains if not any(d in e for e in c.emails)]])
    paid = _rs(req.paid_amount) if req.paid_amount else ""
    on = req.paid_on.isoformat() if req.paid_on else ""
    en = _letter([
        "Subject: Complaint about a suspicious overseas job offer" + (f" ({c.country})" if c.country else ""), "",
        "To the Protector General of Emigrants / Cyber Crime Cell,", "",
        "I received the overseas job offer described below and request you to look into it.", "", "Offer details",
        _rows([("Agent or agency named", c.agent_name), ("Licence number given", c.licence), ("Employer named", c.employer),
               ("Job", c.job_title), ("Country", c.country), ("Route", ", ".join(c.route)), ("Contacts used", contacts),
               ("Amount asked", _rs(c.fee_total) if c.fee_total else ""), ("Amount I paid", paid + (f" on {on}" if paid and on else ""))]),
        "", "What did not match" if issues else "", "\n".join(f"- {f.title['en']}. {f.detail['en']}" for f in issues),
        "", "What happened" if req.what_happened else "", req.what_happened, "",
        "I have kept the original messages, documents and payment records and can provide them.", "",
        f"Name: {req.name or '____________'}", f"Phone: {req.phone or '____________'}", f"Date: {dt.date.today().isoformat()}"])
    hi = _letter([
        "विषय: विदेश में नौकरी के संदिग्ध ऑफ़र की शिकायत", "",
        "सेवा में, प्रोटेक्टर जनरल ऑफ़ एमिग्रेंट्स / साइबर अपराध प्रकोष्ठ,", "",
        "मुझे विदेश में नौकरी का नीचे दिया ऑफ़र मिला है। कृपया इसकी जाँच करें।", "", "ऑफ़र की जानकारी",
        _rows([("एजेंट या एजेंसी", c.agent_name), ("दिया गया लाइसेंस नंबर", c.licence), ("नियोक्ता", c.employer), ("नौकरी", c.job_title),
               ("देश", c.country), ("रास्ता", ", ".join(c.route)), ("संपर्क", contacts),
               ("माँगी गई रकम", _rs(c.fee_total) if c.fee_total else ""), ("मैंने दी रकम", paid + (f" ({on})" if paid and on else ""))]),
        "", "जो मेल नहीं खाया" if issues else "", "\n".join(f"- {f.title['hi']}। {f.detail['hi']}" for f in issues),
        "", "क्या हुआ" if req.what_happened else "", req.what_happened, "",
        "मैंने असली संदेश, काग़ज़ और भुगतान के सबूत सँभालकर रखे हैं और दे सकता/सकती हूँ।", "",
        f"नाम: {req.name or '____________'}", f"फ़ोन: {req.phone or '____________'}", f"तारीख़: {dt.date.today().isoformat()}"])
    return {"en": en, "hi": hi}
