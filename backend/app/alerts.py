"""Email the family when a new alarm appears. Runs once a minute inside the server."""
from __future__ import annotations

import asyncio
import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import select

from .config import settings
from .db import Journey, Session
from .journeys import alerts, purge_expired
from .security import unseal

log = logging.getLogger("prasthan.alerts")

SUBJECT = {
    "help": "URGENT: {name} has asked for help",
    "missed": "{name} missed a check-in",
    "risk_place": "{name} checked in near a place with known trafficking cases",
    "off_route": "{name} checked in from a country that is not in the plan",
    "place_mismatch": "{name} typed a place that does not match the phone's live location",
    "no_location": "{name} checked in without a live location",
    "wrong_pin": "Someone entered the wrong PIN several times on {name}'s journey",
}


def compose(journey: Journey, kinds: list[str]) -> EmailMessage:
    details = unseal(journey.details)
    name = details["traveller_name"].replace("\n", " ").replace("\r", " ")
    message = EmailMessage()
    message["Subject"] = SUBJECT[kinds[0]].format(name=name)
    message["From"], message["To"] = settings.smtp_from, details["family_email"]
    lines = [f"Hello {details['family_name']},", "", *(SUBJECT[k].format(name=name) + "." for k in kinds), ""]
    if "help" in kinds:
        lines += [f"{name} used the secret help PIN. Someone may be watching the phone, so do not mention this alarm "
                  "in a message or call to it.", ""]
    lines += ["Open the family page for the last location, offer details and embassy contacts:",
              f"{settings.public_url}/#/family/{details['family_token']}", "",
              "Government helpline, 24 hours: 1800 11 3090 (from India) or +91 11 2688 5021 (from abroad)."]
    message.set_content("\n".join(lines))
    return message


def send(message: EmailMessage) -> None:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
        if settings.smtp_tls:
            server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)


def run_once() -> int:
    """Email every alarm that has not been sent yet. Returns the number of emails."""
    sent = 0
    with Session() as db:
        purge_expired(db)
        if not settings.email_enabled:
            return 0
        for journey in db.scalars(select(Journey)).all():
            if not unseal(journey.details).get("family_email"):
                continue
            current = [a["kind"] for a in alerts(journey)]
            already = set(filter(None, journey.notified.split(",")))
            new = [k for k in current if k not in already]
            if new:
                try:
                    send(compose(journey, new))
                    sent += 1
                except (OSError, smtplib.SMTPException) as error:
                    log.error("Alert email failed, will retry: %s", type(error).__name__)
                    continue
            # Forget alarms that cleared, so a second missed check-in is emailed too.
            journey.notified = ",".join(current)
            db.commit()
    return sent


async def watch() -> None:
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception:
            log.exception("Alert check failed")
        await asyncio.sleep(60)
