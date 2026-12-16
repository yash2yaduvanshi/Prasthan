"""Compare claims with official records and published rules.

Rules decide every result; no AI model does. A finding is one of:
  verified      an official record or rule agrees with the claim
  contradicted  an official record or rule disagrees with the claim
  warning       nothing is disproved, but it matches a documented pattern or needs an answer
  unchecked     it could not be checked, with the way to check it
The app never says an offer is "safe", and never calls anyone a scammer.
"""
from __future__ import annotations

import datetime as dt
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import httpx
from pydantic import BaseModel

from .config import settings
from .extraction import Claims
from .places import ECR_COUNTRIES, KNOWN_RISK, SOURCES, resolve
from .registry import FREE_MAIL, Agent, normalise_name, registry

Status = Literal["verified", "contradicted", "warning", "unchecked"]
Text = dict[str, str]  # {"en": ..., "hi": ...}

FEE_CAP = 30_000
FEE_CAP_WITH_GST = 35_400
NEW_DOMAIN_DAYS = 180
TARGETED_JOBS = re.compile(
    r"digital|marketing|customer|data entry|typing|chat|tele\s?caller|call cent|crypto|gaming|social media|"
    r"डाटा एंट्री|डेटा एंट्री|कस्टमर|कॉल सेंटर|टेलीकॉलर|डिजिटल|टाइपिंग", re.I)
TARGETED_COUNTRIES = {"Thailand", "Myanmar", "Cambodia", "Laos"}


class Finding(BaseModel):
    code: str
    status: Status
    title: Text
    detail: Text
    ask: Text | None = None
    quote: str = ""
    source: dict | None = None


class Report(BaseModel):
    decision: Literal["stop", "ask", "continue", "not_enough"]
    headline: Text
    next_step: Text
    findings: list[Finding]
    message: Text
    registry_as_on: str


def _t(en: str, hi: str) -> Text:
    return {"en": en, "hi": hi}


def _rs(amount: int) -> str:
    """Indian digit grouping: 120000 -> ₹1,20,000."""
    s = str(amount)
    if len(s) > 3:
        s = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", s[:-3]) + "," + s[-3:]
    return "₹" + s


def _last10(phone: str) -> str:
    return re.sub(r"\D", "", phone)[-10:]


def contact_matches(agent: Agent, claims: Claims) -> bool:
    if {_last10(p) for p in claims.phones} & set(agent.phones):
        return True
    if set(claims.emails) & set(agent.emails):
        return True
    return bool(agent.domains & {d for d in claims.domains if d not in FREE_MAIL})


def _find_agent(claims: Claims) -> tuple[Agent | None, Agent | None]:
    """(agent by licence, agent by name). With several agents of one name, prefer matching contacts."""
    by_licence = registry().by_licence(claims.licence) if claims.licence else None
    named = registry().by_name(claims.agent_name) if claims.agent_name else []
    named = sorted(named, key=lambda a: (not contact_matches(a, claims), a != by_licence))
    return by_licence, (named[0] if named else None)


def check_agent(c: Claims) -> list[Finding]:
    src, as_on = SOURCES["ra_list"], registry().as_on
    by_licence, by_name = _find_agent(c)

    def finding(status: Status, title: Text, detail: Text, ask: Text | None = None, field: str = "agent_name") -> Finding:
        return Finding(code="agent", status=status, title=title, detail=detail, ask=ask,
                       quote=c.evidence.get(field, ""), source=src)

    if by_licence:
        agent = by_licence
        same = not c.agent_name or normalise_name(c.agent_name).replace(" ", "") == normalise_name(agent.name).replace(" ", "")
        if not same:
            return [finding(
                "contradicted", _t("The licence belongs to someone else", "यह लाइसेंस किसी और का है"),
                _t(f"Licence {c.licence} is registered to {agent.name}, {agent.district}. The offer uses the name {c.agent_name}.",
                   f"लाइसेंस {c.licence} सरकारी सूची में {agent.name}, {agent.district} के नाम पर है। ऑफ़र में नाम {c.agent_name} लिखा है।"),
                _t("Why does your licence number belong to another agency?", "आपका लाइसेंस नंबर किसी दूसरी एजेंसी के नाम पर क्यों है?"),
                "licence")]
        if not agent.active:
            return [finding(
                "contradicted", _t("The licence is not active", "लाइसेंस चालू नहीं है"),
                _t(f"The official list shows {agent.name} as “{agent.status}”.", f"सरकारी सूची में {agent.name} की स्थिति “{agent.status}” है।"),
                _t("Can you show your current registration certificate?", "क्या आप अपना मौजूदा पंजीकरण प्रमाणपत्र दिखा सकते हैं?"), "licence")]
        return [finding("verified", _t("The licence is on the official list", "लाइसेंस सरकारी सूची में है"),
                        _t(f"{agent.name}, {agent.district}, {agent.state}. Active on {as_on}.",
                           f"{agent.name}, {agent.district}, {agent.state}। {as_on} को चालू था।"), field="licence"),
                *check_contact(c, agent)]

    if c.licence:
        return [finding(
            "warning", _t("The licence number is not on the list", "लाइसेंस नंबर सूची में नहीं है"),
            _t(f"We could not find {c.licence} in the list dated {as_on}. It may be mistyped, newer than the list, or not real. Search for it on eMigrate.",
               f"{as_on} की सूची में {c.licence} नहीं मिला। नंबर गलत लिखा हो सकता है, सूची के बाद का हो सकता है, या असली नहीं हो सकता। eMigrate पर खोजें।"),
            _t("Please send a photo of your registration certificate from the Ministry of External Affairs.",
               "कृपया विदेश मंत्रालय का अपना पंजीकरण प्रमाणपत्र भेजें।"), "licence")]

    if by_name:
        if not by_name.active:
            return [finding("contradicted", _t("The agency's licence is not active", "एजेंसी का लाइसेंस चालू नहीं है"),
                            _t(f"The official list shows {by_name.name} as “{by_name.status}”.",
                               f"सरकारी सूची में {by_name.name} की स्थिति “{by_name.status}” है।"))]
        return [finding("verified", _t("The agency name is on the official list", "एजेंसी का नाम सरकारी सूची में है"),
                        _t(f"{by_name.name}, {by_name.district}, {by_name.state}. Anyone can copy a name, so check the contact details too.",
                           f"{by_name.name}, {by_name.district}, {by_name.state}। नाम कोई भी कॉपी कर सकता है, इसलिए संपर्क भी जाँचें।")),
                *check_contact(c, by_name)]

    if c.agent_name:
        similar = registry().closest(c.agent_name)
        extra = _t("", "")
        if similar:
            extra = _t(f" The list has a similar name, {similar.name}, but it is not the same.",
                       f" सूची में मिलता-जुलता नाम {similar.name} है, पर यह वही नहीं है।")
        return [finding(
            "warning", _t("The agency is not on the official list", "एजेंसी सरकारी सूची में नहीं है"),
            _t(f"We could not find “{c.agent_name}” in the list dated {as_on}. Agents who recruit for jobs abroad need a government licence.{extra['en']}",
               f"{as_on} की सूची में “{c.agent_name}” नहीं मिला। विदेश में नौकरी दिलाने वाले एजेंट को सरकारी लाइसेंस चाहिए।{extra['hi']}"),
            _t("What is your eMigrate licence number?", "आपका eMigrate लाइसेंस नंबर क्या है?"))]

    return [finding(
        "unchecked", _t("No recruiting agent is named", "किसी एजेंट का नाम नहीं है"),
        _t("The offer does not say who is recruiting you, so there is nothing to look up.",
           "ऑफ़र में नहीं लिखा कि भर्ती कौन कर रहा है, इसलिए जाँचने के लिए कुछ नहीं है।"),
        _t("What is your agency's full name and eMigrate licence number?", "आपकी एजेंसी का पूरा नाम और eMigrate लाइसेंस नंबर क्या है?"))]


def check_contact(c: Claims, agent: Agent) -> list[Finding]:
    src = SOURCES["ra_list"]
    on_record = ", ".join([*(f"+91 {p}" for p in agent.phones[:2]), *agent.emails[:1]])
    if not c.emails and not c.phones and not any(d not in FREE_MAIL for d in c.domains):
        return [Finding(code="contact", status="unchecked", title=_t("No contact details to compare", "मिलाने के लिए संपर्क नहीं है"),
                        detail=_t(f"Call the agency on its registered contact before you reply: {on_record}.",
                                  f"जवाब देने से पहले एजेंसी को उसके दर्ज संपर्क पर फ़ोन करें: {on_record}।"), source=src)]
    if contact_matches(agent, c):
        return [Finding(code="contact", status="verified", title=_t("The contact details match the official record", "संपर्क सरकारी रिकॉर्ड से मिलता है"),
                        detail=_t("A phone number, email or website in the offer is the one registered for this agency.",
                                  "ऑफ़र का फ़ोन, ईमेल या वेबसाइट वही है जो इस एजेंसी के नाम दर्ज है।"), source=src)]
    return [Finding(
        code="contact", status="warning", title=_t("The contact details are not the agency's registered ones", "संपर्क एजेंसी का दर्ज संपर्क नहीं है"),
        detail=_t(f"Someone may be using a real agency's name. Call the agency on its registered contact and ask about this offer: {on_record}.",
                  f"हो सकता है कोई असली एजेंसी का नाम इस्तेमाल कर रहा हो। दर्ज संपर्क पर फ़ोन करके इस ऑफ़र के बारे में पूछें: {on_record}।"),
        quote=", ".join([*c.phones[:2], *c.emails[:2]]), source=src)]


def check_visa(c: Claims) -> list[Finding]:
    quote = c.evidence.get("visa", "")
    src = SOURCES["bangkok_advisory"] if c.country == "Thailand" else SOURCES["mea_advisory"]
    if c.visa == "tourist":
        return [Finding(
            code="visa", status="contradicted", title=_t("You cannot work on this visa", "इस वीज़ा पर काम नहीं कर सकते"),
            detail=_t("The offer uses a tourist, visit, visa-free or on-arrival entry. The government says a valid job offer needs a work visa, and tourist entry is only for tourism.",
                      "ऑफ़र में टूरिस्ट, विज़िट, वीज़ा-फ़्री या ऑन-अराइवल एंट्री है। सरकार के अनुसार असली नौकरी के लिए वर्क वीज़ा चाहिए। टूरिस्ट एंट्री सिर्फ़ घूमने के लिए है।"),
            ask=_t("Please send the work visa before I travel.", "कृपया यात्रा से पहले वर्क वीज़ा भेजें।"), quote=quote, source=src)]
    if c.visa == "work":
        return [Finding(
            code="visa", status="unchecked", title=_t("A work visa is promised, not proven", "वर्क वीज़ा का वादा है, सबूत नहीं"),
            detail=_t("This is the right kind of visa. Get a copy and ask that country's embassy to confirm it before you pay or travel.",
                      "वीज़ा का प्रकार सही है। पैसे देने या यात्रा से पहले कॉपी लें और उस देश के दूतावास से पुष्टि करें।"),
            ask=_t("Please send a copy of the work visa or permit.", "कृपया वर्क वीज़ा या परमिट की कॉपी भेजें।"), quote=quote, source=SOURCES["mea_advisory"])]
    return [Finding(
        code="visa", status="unchecked", title=_t("The visa type is missing", "वीज़ा का प्रकार नहीं लिखा"),
        detail=_t("You need a work visa for a job abroad. The offer does not mention one.", "विदेश में नौकरी के लिए वर्क वीज़ा चाहिए। ऑफ़र में इसका ज़िक्र नहीं है।"),
        ask=_t("Which visa will I travel on?", "मैं किस वीज़ा पर जाऊँगा/जाऊँगी?"), source=SOURCES["mea_advisory"])]


def check_fee(c: Claims) -> list[Finding]:
    src, quote, out = SOURCES["fee_rule"], c.evidence.get("fee_total", ""), []
    fee = c.fee_total
    asked = _rs(fee or 0)
    asks_en, asks_hi = (f"at least {asked}", f"कम से कम {asked}") if c.fee_converted else (asked, asked)
    if fee is None:
        out.append(Finding(
            code="fee", status="unchecked", title=_t("No fee is mentioned", "किसी फ़ीस का ज़िक्र नहीं है"),
            detail=_t(f"If they ask later, the legal limit for an agent's service charge is {_rs(FEE_CAP)} plus GST, with a receipt.",
                      f"बाद में माँगें तो याद रखें: एजेंट का सर्विस चार्ज ज़्यादा से ज़्यादा {_rs(FEE_CAP)} + GST है, और रसीद ज़रूरी है।"),
            ask=_t("What is the total cost to me, in writing?", "मुझे कुल कितना देना होगा? लिखकर दें।"), source=src))
    elif fee > FEE_CAP_WITH_GST:
        out.append(Finding(
            code="fee", status="contradicted", title=_t("The fee is above the legal limit", "फ़ीस क़ानूनी सीमा से ज़्यादा है"),
            detail=_t(f"The offer asks for {asks_en}. An agent may charge a worker at most {_rs(FEE_CAP)} plus 18% GST ({_rs(FEE_CAP_WITH_GST)}). The rule says the employer pays for the visa, medical test and air ticket.",
                      f"ऑफ़र में {asks_hi} माँगे गए हैं। एजेंट कामगार से ज़्यादा से ज़्यादा {_rs(FEE_CAP)} + 18% GST ({_rs(FEE_CAP_WITH_GST)}) ले सकता है। नियम के अनुसार वीज़ा, मेडिकल और हवाई टिकट का ख़र्च नियोक्ता देता है।"),
            ask=_t("Please give a written breakdown of this fee and an official receipt.", "कृपया इस फ़ीस का लिखित हिसाब और पक्की रसीद दें।"),
            quote=quote, source=src))
    elif fee > 0 and {"visa", "medical", "ticket"} & set(c.fee_items):
        out.append(Finding(
            code="fee", status="warning", title=_t("You are being charged for the employer's costs", "आपसे नियोक्ता का ख़र्च माँगा जा रहा है"),
            detail=_t(f"The total of {_rs(fee)} is under the limit, but the rule says the employer pays for the visa, medical test and air ticket.",
                      f"कुल {_rs(fee)} सीमा के अंदर है, पर नियम के अनुसार वीज़ा, मेडिकल और हवाई टिकट का ख़र्च नियोक्ता देता है।"),
            ask=_t("Why am I paying for the visa, medical test or ticket?", "वीज़ा, मेडिकल या टिकट का पैसा मुझसे क्यों?"), quote=quote, source=src))
    elif fee > 0:
        out.append(Finding(
            code="fee", status="verified", title=_t("The fee is within the legal limit", "फ़ीस क़ानूनी सीमा में है"),
            detail=_t(f"The offer asks for {_rs(fee)}. The limit is {_rs(FEE_CAP)} plus GST. Only a licensed agent may charge it, and must give a receipt.",
                      f"ऑफ़र में {_rs(fee)} माँगे गए हैं। सीमा {_rs(FEE_CAP)} + GST है। सिर्फ़ लाइसेंस वाला एजेंट ही ले सकता है, और रसीद देनी होगी।"),
            quote=quote, source=src))
    if "cash" in c.payment and fee != 0:
        out.append(Finding(
            code="payment", status="contradicted", title=_t("Agents may not take cash", "एजेंट नक़द नहीं ले सकते"),
            detail=_t("The rule allows only digital payment or a bank draft. Cash leaves you with no proof.",
                      "नियम के अनुसार सिर्फ़ डिजिटल भुगतान या बैंक ड्राफ़्ट चलता है। नक़द देने पर आपके पास कोई सबूत नहीं रहता।"),
            ask=_t("Please give the agency's bank account, in the agency's name.", "कृपया एजेंसी के नाम वाला बैंक खाता दें।"), source=src))
    elif "upi" in c.payment:
        out.append(Finding(
            code="payment", status="warning", title=_t("Check who receives the payment", "देखें कि पैसा किसे जा रहा है"),
            detail=_t("UPI shows the receiver's name before you pay. If it is a person and not the agency, do not pay.",
                      "UPI में भुगतान से पहले पाने वाले का नाम दिखता है। अगर एजेंसी की जगह किसी व्यक्ति का नाम हो, तो पैसे न भेजें।"), source=src))
    return out


def check_route(c: Claims) -> list[Finding]:
    out: list[Finding] = []
    places = [p for p in (resolve(n) for n in c.route) if p]
    risky = [p for p in places if p.name in KNOWN_RISK]
    for place in risky[:3]:
        out.append(Finding(
            code="route_risk", status="contradicted" if c.land_crossing else "warning",
            title=_t(f"The route passes through {place.name}", f"रास्ता {place.name} से होकर जाता है"),
            detail=_t(f"Indians taken by fake job networks have been held at or moved through {place.name}, {place.country}. Do not go there for a job.",
                      f"नकली नौकरी वाले गिरोहों ने भारतीयों को {place.name}, {place.country} में रखा है या वहाँ से ले गए हैं। नौकरी के लिए वहाँ न जाएँ।"),
            ask=_t(f"Why does the route go to {place.name}?", f"रास्ता {place.name} क्यों जाता है?"),
            quote=c.evidence.get("route", ""), source=SOURCES[KNOWN_RISK[place.name]]))
    others = list(dict.fromkeys(p.country for p in places if p.country not in ("India", c.country)))
    if c.country and others and not risky:
        names = ", ".join(others)
        out.append(Finding(
            code="route_country", status="contradicted" if c.land_crossing else "warning",
            title=_t("The route goes to a different country", "रास्ता दूसरे देश में जाता है"),
            detail=_t(f"The job is in {c.country}, but the travel plan includes {names}. Victims are often flown to one country and driven into another.",
                      f"नौकरी {c.country} में है, पर यात्रा में {names} भी है। पीड़ितों को अक्सर एक देश की फ़्लाइट से ले जाकर गाड़ी से दूसरे देश पहुँचाया जाता है।"),
            ask=_t(f"Why does the trip include {names}?", f"यात्रा में {names} क्यों है?"),
            quote=c.evidence.get("route", ""), source=SOURCES["bangkok_advisory"]))
    if c.land_crossing and not out:
        out.append(Finding(
            code="route_border", status="warning", title=_t("You are told to cross a border by land", "सीमा सड़क से पार करने को कहा गया है"),
            detail=_t("Embassy advisories describe victims being flown to one country and then taken over a land border.",
                      "दूतावास की चेतावनियों के अनुसार पीड़ितों को पहले एक देश ले जाया जाता है, फिर सड़क से सीमा पार कराई जाती है।"),
            quote=c.evidence.get("route", ""), source=SOURCES["bangkok_advisory"]))
    return out


def check_role(c: Claims) -> list[Finding]:
    if c.country in TARGETED_COUNTRIES and c.job_title and TARGETED_JOBS.search(c.job_title):
        src = {"Cambodia": "cambodia_advisory", "Myanmar": "yangon_advisory", "Thailand": "thailand_jobs"}.get(c.country, "laos_advisory")
        return [Finding(
            code="role", status="warning", title=_t("This job matches an official warning", "यह नौकरी सरकारी चेतावनी से मिलती है"),
            detail=_t(f"Indian embassies have warned about fake online, call-centre and marketing jobs in this region. Contact the Indian embassy for {c.country} before you accept.",
                      f"भारतीय दूतावासों ने इस इलाके में ऑनलाइन, कॉल सेंटर और मार्केटिंग की नकली नौकरियों की चेतावनी दी है। हाँ कहने से पहले {c.country} के भारतीय दूतावास से पूछें।"),
            ask=_t("What is the employer's full name and office address, so I can ask the embassy?", "नियोक्ता का पूरा नाम और दफ़्तर का पता क्या है, ताकि मैं दूतावास से पूछ सकूँ?"),
            quote=c.evidence.get("job_title", ""), source=SOURCES[src])]
    return []


def check_conduct(c: Claims) -> list[Finding]:
    out = []
    if c.asks_to_hide_purpose:
        out.append(Finding(
            code="hide", status="contradicted", title=_t("You are told to hide the real reason for travel", "यात्रा की असली वजह छिपाने को कहा गया है"),
            detail=_t("A genuine employer gives you a work visa, so there is nothing to hide from immigration. Tell the officer the truth. They can help you.",
                      "असली नियोक्ता वर्क वीज़ा देता है, इसलिए इमिग्रेशन से कुछ छिपाना नहीं पड़ता। अधिकारी को सच बताएँ। वे आपकी मदद कर सकते हैं।"),
            quote=c.evidence.get("asks_to_hide_purpose", ""), source=SOURCES["mea_advisory"]))
    if c.asks_for_passport:
        out.append(Finding(
            code="passport", status="warning", title=_t("They want your original passport", "वे आपका असली पासपोर्ट माँग रहे हैं"),
            detail=_t("Without it you cannot leave or prove who you are. Give a copy. If a visa office needs the original, submit it yourself and keep the receipt.",
                      "इसके बिना आप न लौट सकते हैं, न अपनी पहचान साबित कर सकते हैं। सिर्फ़ कॉपी दें। वीज़ा दफ़्तर को असली चाहिए तो ख़ुद जमा करें और रसीद रखें।"),
            ask=_t("I will submit my passport to the visa centre myself. Which centre is it?", "पासपोर्ट मैं ख़ुद वीज़ा सेंटर में जमा करूँगा/करूँगी। कौन सा सेंटर है?"),
            quote=c.evidence.get("asks_for_passport", "")))
    if c.pressure or c.no_interview:
        both = c.evidence.get("no_interview") or c.evidence.get("pressure", "")
        out.append(Finding(
            code="pressure", status="warning", title=_t("They are rushing you", "वे आपसे जल्दी करवा रहे हैं"),
            detail=_t("A short deadline or a job with no interview leaves you no time to check. A real job will still be there tomorrow.",
                      "कम समय या बिना इंटरव्यू की नौकरी आपको जाँचने का मौका नहीं देती। असली नौकरी कल भी रहेगी।"), quote=both))
    return out


def check_contract(c: Claims) -> list[Finding]:
    en = "A valid offer comes with a contract signed by the employer, the agent and you, showing the salary and terms."
    hi = "असली ऑफ़र के साथ ऐसा अनुबंध होता है जिस पर नियोक्ता, एजेंट और आपके हस्ताक्षर हों, और वेतन व शर्तें लिखी हों।"
    title = _t("Ask to see the contract", "अनुबंध देखने को माँगें") if c.contract_mentioned else _t("No contract is mentioned", "अनुबंध का ज़िक्र नहीं है")
    return [Finding(code="contract", status="unchecked", title=title, detail=_t(en, hi),
                    ask=_t("Please send the employment contract signed by the employer.", "कृपया नियोक्ता के हस्ताक्षर वाला अनुबंध भेजें।"),
                    quote=c.evidence.get("contract_mentioned", ""), source=SOURCES["mea_advisory"])]


def check_clearance(c: Claims) -> list[Finding]:
    if c.country not in ECR_COUNTRIES:
        return []
    return [Finding(
        code="clearance", status="unchecked", title=_t("You may need emigration clearance", "आपको उत्प्रवास मंज़ूरी (EC) चाहिए हो सकता है"),
        detail=_t(f"If your passport says ECR, you need government clearance through eMigrate before you leave for a job in {c.country}. A licensed agent applies for it.",
                  f"अगर आपके पासपोर्ट पर ECR लिखा है, तो {c.country} में नौकरी पर जाने से पहले eMigrate से सरकार की उत्प्रवास मंज़ूरी चाहिए। लाइसेंस वाला एजेंट इसके लिए आवेदन करता है।"),
        ask=_t("Will you apply for my emigration clearance on eMigrate?", "क्या आप eMigrate पर मेरे उत्प्रवास मंज़ूरी (EC) के लिए आवेदन करेंगे?"),
        source=SOURCES["emigrate"])]


CIN_STATES = set("AN AP AR AS BR CH CT CG DD DL DN GA GJ HP HR JH JK KA KL LA LD LH MH ML MN MP MZ NL OD OR PB PY RJ SK TG TN TR TS UK UP UR UT WB".split())


def check_cin(c: Claims) -> list[Finding]:
    if not c.cin:
        return []
    m = re.fullmatch(r"[LU]\d{5}([A-Z]{2})(\d{4})[A-Z]{3}\d{6}", c.cin)
    src, quote = SOURCES["mca"], c.evidence.get("cin", "")
    if not m or m[1] not in CIN_STATES or not 1850 <= int(m[2]) <= dt.date.today().year:
        return [Finding(
            code="cin", status="contradicted", title=_t("The company number is not a valid one", "कंपनी नंबर सही नहीं है"),
            detail=_t(f"Indian company numbers (CIN) follow a fixed 21-character pattern with a state and a year. {c.cin} does not fit it.",
                      f"भारतीय कंपनी नंबर (CIN) 21 अक्षरों का होता है, जिसमें राज्य और साल तय जगह पर होते हैं। {c.cin} ऐसा नहीं है।"),
            quote=quote, source=src)]
    return [Finding(
        code="cin", status="unchecked", title=_t("Look up the company number", "कंपनी नंबर जाँचें"),
        detail=_t(f"{c.cin} has the right format and says the company was registered in {m[2]}. Search for it on the MCA site and compare the name.",
                  f"{c.cin} का प्रारूप सही है और इसके अनुसार कंपनी {m[2]} में बनी। MCA साइट पर खोजकर नाम मिलाएँ।"), quote=quote, source=src)]


def domain_registered_on(domain: str) -> dt.date | None:
    """First registration date from the public RDAP service, or None if it is not published."""
    if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}", domain):
        return None
    labels = domain.split(".")
    second_level = {"co", "com", "org", "net", "gov", "ac", "edu", "in"}
    base = ".".join(labels[-3:] if len(labels) > 2 and labels[-2] in second_level else labels[-2:])
    try:
        reply = httpx.get(f"https://rdap.org/domain/{base}", timeout=5, follow_redirects=True)
        reply.raise_for_status()
        for event in reply.json().get("events", []):
            if event.get("eventAction") == "registration":
                return dt.date.fromisoformat(event["eventDate"][:10])
    except (httpx.HTTPError, ValueError, KeyError):
        pass
    return None


def check_domains(c: Claims) -> list[Finding]:
    by_licence, by_name = _find_agent(c)
    known = (by_licence or by_name).domains if (by_licence or by_name) else set()
    domains = [d for d in c.domains if d not in FREE_MAIL and d not in known and not d.endswith((".gov.in", ".nic.in")) and d != "gov.in"][:3]
    if not domains or not settings.domain_lookup:
        return []
    with ThreadPoolExecutor(3) as pool:
        dates = list(pool.map(domain_registered_on, domains))
    out, today = [], dt.date.today()
    for domain, date in zip(domains, dates, strict=True):
        if not date:
            out.append(Finding(code="domain", status="unchecked", title=_t(f"We could not look up {domain}", f"{domain} की जानकारी नहीं मिली"),
                               detail=_t("Its registration date is not available right now. Type the employer's official address yourself and compare.",
                                         "इसकी पंजीकरण तारीख़ अभी उपलब्ध नहीं है। नियोक्ता की असली वेबसाइट ख़ुद खोलकर मिलाएँ।"), source=SOURCES["rdap"]))
        elif (today - date).days < NEW_DOMAIN_DAYS:
            out.append(Finding(code="domain", status="warning", title=_t(f"{domain} is very new", f"{domain} बहुत नई वेबसाइट है"),
                               detail=_t(f"It was registered on {date}, {(today - date).days} days ago. Fake companies often use new websites.",
                                         f"यह {date} को बनी, यानी {(today - date).days} दिन पहले। नकली कंपनियाँ अक्सर नई वेबसाइट इस्तेमाल करती हैं।"),
                               ask=_t("How long has the company been operating?", "कंपनी कब से काम कर रही है?"), source=SOURCES["rdap"]))
        else:
            out.append(Finding(code="domain", status="verified", title=_t(f"{domain} is not a new website", f"{domain} नई वेबसाइट नहीं है"),
                               detail=_t(f"It was registered on {date}. That shows its age only, not that this offer is genuine.",
                                         f"यह {date} को बनी। इससे सिर्फ़ इसकी उम्र पता चलती है, ऑफ़र असली होना नहीं।"), source=SOURCES["rdap"]))
    return out


_ORDER = {"contradicted": 0, "warning": 1, "unchecked": 2, "verified": 3}


def build_report(claims: Claims) -> Report:
    findings = [f for check in (check_agent, check_visa, check_fee, check_route, check_role, check_conduct, check_domains,
                                check_cin, check_contract, check_clearance) for f in check(claims)]
    findings.sort(key=lambda f: _ORDER[f.status])
    counts = {s: sum(f.status == s for f in findings) for s in _ORDER}

    if counts["contradicted"]:
        decision = "stop"
        headline = _t("Don't pay or travel yet", "अभी न पैसे दें, न यात्रा करें")
        step = _t("Official records or rules disagree with this offer. Keep your documents and money, and call the free government helpline 1800 11 3090.",
                  "यह ऑफ़र सरकारी रिकॉर्ड या नियमों से मेल नहीं खाता। अपने काग़ज़ और पैसे अपने पास रखें और मुफ़्त सरकारी हेल्पलाइन 1800 11 3090 पर फ़ोन करें।")
    elif counts["warning"]:
        decision = "ask"
        headline = _t("Get answers before you go further", "आगे बढ़ने से पहले जवाब लें")
        step = _t("Nothing is disproved, but some points need an answer. Send the questions below, and don't pay until each one is settled.",
                  "कुछ ग़लत साबित नहीं हुआ, पर कुछ बातों का जवाब चाहिए। नीचे दिए सवाल भेजें, और हर जवाब मिलने तक पैसे न दें।")
    elif not any(f.code in ("agent", "contact") and f.status == "verified" for f in findings):
        decision = "not_enough"
        headline = _t("There isn't enough here to check", "जाँचने के लिए जानकारी कम है")
        step = _t("The offer leaves out basic facts. Send the questions below and check again with the answers.",
                  "ऑफ़र में ज़रूरी बातें नहीं हैं। नीचे दिए सवाल भेजें और जवाब के साथ फिर जाँचें।")
    else:
        decision = "continue"
        headline = _t("No conflict with official records", "सरकारी रिकॉर्ड से कोई टकराव नहीं")
        step = _t("This is not proof that the job is real. Finish the open checks below before you pay or travel.",
                  "इससे यह साबित नहीं होता कि नौकरी असली है। पैसे देने या यात्रा से पहले नीचे की बाक़ी जाँच पूरी करें।")

    asks = list({f.ask["en"]: f.ask for f in findings if f.ask}.values())[:7]
    message = _t(
        "Hello, before I go ahead with this job offer I need these details in writing:\n" + "\n".join(f"{i}. {a['en']}" for i, a in enumerate(asks, 1)),
        "नमस्ते, इस नौकरी पर आगे बढ़ने से पहले मुझे ये जानकारी लिखित में चाहिए:\n" + "\n".join(f"{i}. {a['hi']}" for i, a in enumerate(asks, 1)))
    return Report(decision=decision, headline=headline, next_step=step, findings=findings, message=message,
                  registry_as_on=registry().as_on)
