"""Prasthan web API. Also serves the built web app, so one container runs everything."""
from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Iterator
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text as sql
from sqlalchemy.orm import Session as DbSession

from . import alerts, journeys, speech
from .ai_reader import fill_gaps
from .checks import Report, build_report
from .complaint import ComplaintRequest, draft
from .config import ROOT, settings
from .contacts import contacts_for
from .db import Journey, Session, create_tables
from .extraction import Claims, read_claims
from .places import CITIES, COUNTRIES
from .reading import MAX_BYTES, MAX_CHARS, UnreadableFile, clean, photos_supported, read_file
from .registry import registry
from .security import RateLimiter

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
WEB = ROOT.parent / "frontend" / "dist"


@contextlib.asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()
    registry()  # load once, before the first person waits for it
    task = asyncio.create_task(alerts.watch())
    yield
    task.cancel()


app = FastAPI(title="Prasthan API", version="1.0.0", lifespan=lifespan,
              docs_url=None if settings.production else "/api/docs", openapi_url=None if settings.production else "/api/openapi.json")
limiter = RateLimiter(settings.rate_limit_per_minute)
CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/"):
        if int(request.headers.get("content-length") or 0) > MAX_BYTES + 200_000:
            return JSONResponse({"detail": "This file is larger than 10 MB. Send a photo or a smaller file."}, 413)
        if not limiter.allow(request.client.host if request.client else "unknown"):
            return JSONResponse({"detail": "Too many requests. Wait a minute and try again."}, 429)
    response = await call_next(request)
    response.headers.update({
        "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "geolocation=(self), microphone=(self), camera=()"})
    if not request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = CSP
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if settings.production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


def db() -> Iterator[DbSession]:
    with Session() as session:
        yield session


Db = Annotated[DbSession, Depends(db)]
Token = Annotated[str, Header(alias="X-Journey-Token", max_length=100)]


def _journey(session: DbSession, token: str, role: Literal["traveller", "family"]) -> Journey:
    journey = journeys.find(session, token, role)
    if not journey:
        raise HTTPException(404, "This link is not valid, or the journey has been deleted.")
    return journey


@app.get("/api/health")
def health(session: Db) -> dict:
    session.execute(sql("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/meta")
def meta() -> dict:
    reg = registry()
    return {"agents": sum(a.active for a in reg.agents), "as_on": reg.as_on, "source_url": reg.source_url, "countries": COUNTRIES,
            "cities": {name: c[0] for name, c in CITIES.items()}, "demo": settings.demo_mode,
            "email_alerts": settings.email_enabled, "ai_reader": settings.llm_enabled, "reads_photos": photos_supported()}


@app.get("/api/agents")
def search_agents(q: Annotated[str, Query(min_length=3, max_length=100)]) -> list[dict]:
    return [{"name": a.name, "licence": a.rc, "raid": a.raid, "district": a.district, "state": a.state, "status": a.status,
             "phones": a.phones, "emails": a.emails, "score": s} for a, s in registry().search(q)]


@app.get("/api/contacts")
def contacts(country: Annotated[list[str], Query(max_length=10)] = []) -> dict:  # noqa: B006
    return contacts_for(country)


class CheckResult(BaseModel):
    text: str
    claims: Claims
    report: Report


@app.post("/api/offers/read")
async def read_offer(text: Annotated[str, Form(max_length=MAX_CHARS * 2)] = "", file: Annotated[UploadFile | None, File()] = None) -> CheckResult:
    parts = [clean(text)]
    if file:
        data = await file.read(MAX_BYTES + 1)
        try:
            parts.append(await run_in_threadpool(read_file, data))
        except UnreadableFile as error:
            raise HTTPException(422, str(error)) from None
    full = "\n".join(p for p in parts if p)[:MAX_CHARS]
    if len(full) < 15:
        raise HTTPException(422, "We found almost no text. Try a clearer photo, or paste the message.")

    def work() -> CheckResult:
        claims = fill_gaps(read_claims(full), full)
        return CheckResult(text=full, claims=claims, report=build_report(claims))

    return await run_in_threadpool(work)


@app.post("/api/speech")
async def speech_to_text(file: Annotated[UploadFile, File()], lang: Annotated[Literal["en", "hi"], Form()]) -> dict[str, str]:
    """Turn a short recording into text. The recording is not saved."""
    data = await file.read(MAX_BYTES + 1)
    try:
        return {"text": await run_in_threadpool(speech.transcribe, data, lang)}
    except speech.SpeechError as error:
        raise HTTPException(error.status, error.code) from None


@app.post("/api/offers/check")
def check_offer(claims: Claims) -> Report:
    """Check again after the person corrects what was read."""
    return build_report(claims)


@app.post("/api/complaints/draft")
def complaint(request: ComplaintRequest) -> dict[str, str]:
    return draft(request)


@app.post("/api/journeys", status_code=201)
def start_journey(new: journeys.NewJourney, session: Db) -> dict[str, str]:
    traveller, family = journeys.create(session, new)
    return {"traveller_token": traveller, "family_token": family}


@app.get("/api/journeys/traveller")
def traveller(session: Db, token: Token) -> dict:
    return journeys.traveller_view(_journey(session, token, "traveller"))


@app.post("/api/journeys/traveller/check-ins")
def check_in(entry: journeys.CheckIn, session: Db, token: Token) -> dict:
    journey = _journey(session, token, "traveller")
    if journey.ended_at:
        raise HTTPException(409, "This journey has ended.")
    try:
        journeys.check_in(session, journey, entry)
    except journeys.PinError as error:
        raise HTTPException(423 if error.locked else 401, "Too many tries. Wait 15 minutes." if error.locked else "That PIN is not right.") from None
    return journeys.traveller_view(journey)


@app.get("/api/journeys/family")
def family(session: Db, token: Token) -> dict:
    return journeys.family_view(_journey(session, token, "family"))


class DeleteRequest(BaseModel):
    confirm: Literal["delete"] = Field(description="Guards against an accidental call")


@app.post("/api/journeys/family/delete", status_code=204)
def delete_journey(_request: DeleteRequest, session: Db, token: Token) -> None:
    """Only the family link can delete, so whoever holds the traveller's phone cannot erase the record."""
    session.delete(_journey(session, token, "family"))
    session.commit()


if WEB.exists():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def web_app(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(404, "Not found.")
        target = (WEB / path).resolve()
        if path and target.is_file() and WEB.resolve() in target.parents:
            return FileResponse(target)
        return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
