"""Lookups in the official list of licensed recruiting agents."""
from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from functools import lru_cache

from rapidfuzz import fuzz, process

from .config import DATA

FREE_MAIL = {"gmail.com", "yahoo.com", "yahoo.co.in", "yahoo.in", "hotmail.com", "outlook.com", "rediffmail.com",
             "live.com", "icloud.com", "protonmail.com", "proton.me", "ymail.com", "aol.com", "zoho.com", "mail.com"}
_LEGAL = re.compile(r"\b(PRIVATE|PVT|LIMITED|LTD|LLP|OPC|M/S|MS|THE|CO|COMPANY|AND)\b")


def normalise_name(name: str) -> str:
    """Upper case, no punctuation or legal suffixes: "M/s. Al-Amana Travels Pvt. Ltd." -> "AL AMANA TRAVELS"."""
    name = _LEGAL.sub(" ", name.upper().replace("&", " AND ").replace("M/S", " "))
    return re.sub(r"[^A-Z0-9]+", " ", _LEGAL.sub(" ", re.sub(r"[^A-Z0-9/]+", " ", name))).strip()


def normalise_licence(value: str) -> str:
    return re.sub(r"[^A-Z0-9+/]", "", value.upper()).replace("PLUS", "+")


@dataclass(frozen=True)
class Agent:
    raid: str
    name: str
    signatory: str
    state: str
    district: str
    rc: str
    emails: tuple[str, ...]
    phones: tuple[str, ...]
    status: str
    website: str

    @property
    def active(self) -> bool:
        return self.status.lower() == "active"

    @property
    def domains(self) -> set[str]:
        found = {e.split("@")[1] for e in self.emails}
        site = re.sub(r"^(https?://)?(www\.)?", "", self.website.lower().replace(",", ".")).split("/")[0]
        if "." in site and not site.endswith("emigrate.gov.in"):
            found.add(site)
        return {d for d in found if d not in FREE_MAIL}


class Registry:
    def __init__(self, payload: dict):
        self.as_on: str = payload["as_on"]
        self.source_url: str = payload["source_url"]
        self.agents = [Agent(**{**a, "emails": tuple(a["emails"]), "phones": tuple(a["phones"])})
                       for a in payload["agents"]]
        self._by_licence: dict[str, Agent] = {}
        self._by_name: dict[str, list[Agent]] = {}
        for agent in self.agents:
            self._by_licence[agent.raid.upper()] = agent
            self._by_licence[normalise_licence(agent.rc)] = agent
            self._by_name.setdefault(normalise_name(agent.name).replace(" ", ""), []).append(agent)
        self._names = {i: normalise_name(a.name) for i, a in enumerate(self.agents)}

    def by_licence(self, value: str) -> Agent | None:
        key = normalise_licence(value)
        return self._by_licence.get(key) or self._by_licence.get("B-" + key) or self._by_licence.get(
            re.sub(r"^B(?=\d)", "B-", key)) or self._licence_without_dash(key)

    def _licence_without_dash(self, key: str) -> Agent | None:
        return self._by_licence.get(re.sub(r"^(B)/?(\d)", r"\1-\2", key))

    def by_name(self, name: str) -> list[Agent]:
        """Agents whose name is the same once case, spacing and legal suffixes are ignored."""
        key = normalise_name(name).replace(" ", "")
        return self._by_name.get(key, []) if len(key) >= 4 else []

    def search(self, query: str, limit: int = 8, cutoff: int = 70) -> list[tuple[Agent, int]]:
        agent = self.by_licence(query)
        if agent:
            return [(agent, 100)]
        hits = process.extract(normalise_name(query), self._names, scorer=fuzz.token_set_ratio,
                               limit=limit * 3, score_cutoff=cutoff)
        # token_set_ratio finds candidates; the plain ratio puts the closest spelling first.
        ranked = sorted(((self.agents[i], round(0.5 * score + 0.5 * fuzz.ratio(normalise_name(query), n)))
                         for n, score, i in hits), key=lambda h: -h[1])
        return ranked[:limit]

    def closest(self, name: str) -> Agent | None:
        """A different agent with a confusingly similar name, if there is one."""
        hit = process.extractOne(normalise_name(name), self._names, scorer=fuzz.ratio, score_cutoff=86)
        return self.agents[hit[2]] if hit else None


@lru_cache(maxsize=1)
def registry() -> Registry:
    with gzip.open(DATA / "agents.json.gz", "rt", encoding="utf-8") as fh:
        return Registry(json.load(fh))
