"""Place names in text, and which country a coordinate is in."""
from __future__ import annotations

import gzip
import json
import math
import re
from dataclasses import dataclass
from functools import lru_cache

from .config import DATA

_raw = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
SOURCES: dict[str, dict] = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
COUNTRIES: list[str] = list(_raw["countries"])
CITIES: dict[str, list] = _raw["cities"]
KNOWN_RISK: dict[str, str] = _raw["known_risk"]
ECR_COUNTRIES: set[str] = set(_raw["ecr_countries"])

RISK_RADIUS_KM = 12


@dataclass(frozen=True)
class Place:
    name: str
    country: str
    start: int = 0
    end: int = 0

    @property
    def is_city(self) -> bool:
        return self.name != self.country


_alias: dict[str, tuple[str, str]] = {}
for _country, _names in _raw["countries"].items():
    for _n in _names:
        _alias[_n.lower()] = (_country, _country)
for _city, (_country, _lat, _lon, _names) in CITIES.items():
    for _n in _names:
        _alias[_n.lower()] = (_city, _country)

# Longest alias first, so "Kuwait City" wins over "Kuwait". \b does not work after
# Devanagari vowel signs, so word edges are written as "no word character or mark".
_EDGE = r"[\wऀ-ॿ]"
_pattern = re.compile(
    rf"(?<!{_EDGE})(" + "|".join(re.escape(a) for a in sorted(_alias, key=len, reverse=True)) + rf")(?!{_EDGE})",
    re.I,
)


def find_places(text: str) -> list[Place]:
    """Every known place in the order it appears, without repeats."""
    seen, found = set(), []
    for match in _pattern.finditer(text):
        name, country = _alias[match.group(1).lower()]
        if name not in seen:
            seen.add(name)
            found.append(Place(name, country, match.start(), match.end()))
    return found


def resolve(name: str) -> Place | None:
    places = find_places(name or "")
    cities = [p for p in places if p.is_city]
    return (cities or places or [None])[0]


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 12742 * math.asin(math.sqrt(a))


def nearby_risk(lat: float, lon: float) -> str | None:
    """The closest place with documented trafficking cases, if it is within RISK_RADIUS_KM."""
    near = [(distance_km(lat, lon, CITIES[n][1], CITIES[n][2]), n) for n in KNOWN_RISK]
    km, name = min(near)
    return name if km <= RISK_RADIUS_KM else None


def nearest_city(lat: float, lon: float, within_km: float = 50) -> str | None:
    km, name = min((distance_km(lat, lon, c[1], c[2]), n) for n, c in CITIES.items())
    return name if km <= within_km else None


@lru_cache(maxsize=1)
def _borders() -> list[tuple[str, tuple[float, float, float, float], list]]:
    """Natural Earth 1:10m borders, decoded from TopoJSON into rings."""
    with gzip.open(DATA / "countries-10m.topo.json.gz", "rt", encoding="utf-8") as fh:
        topo = json.load(fh)
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        points = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            points.append((x * sx + tx, y * sy + ty))
        arcs.append(points)

    def ring(indexes: list[int]) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for i in indexes:
            part = arcs[i] if i >= 0 else arcs[~i][::-1]
            out += part[1:] if out else part
        return out

    result = []
    for shape in topo["objects"]["countries"]["geometries"]:
        if shape["type"] not in ("Polygon", "MultiPolygon"):
            continue
        polygons = [shape["arcs"]] if shape["type"] == "Polygon" else shape["arcs"]
        for polygon in polygons:
            rings = [ring(r) for r in polygon]
            xs, ys = [p[0] for p in rings[0]], [p[1] for p in rings[0]]
            result.append((shape["properties"]["name"], (min(xs), min(ys), max(xs), max(ys)), rings))
    return result


def _inside(lon: float, lat: float, ring: list[tuple[float, float]]) -> bool:
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        (xi, yi), (xj, yj) = ring[i], ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def country_at(lat: float, lon: float) -> str | None:
    for name, (x0, y0, x1, y1), rings in _borders():
        if x0 <= lon <= x1 and y0 <= lat <= y1 and _inside(lon, lat, rings[0]):
            if not any(_inside(lon, lat, hole) for hole in rings[1:]):
                return name
    return None


BORDER_MARGIN_KM = 8


@dataclass(frozen=True)
class Position:
    """Where a coordinate is. The map is off by a few km along river borders, so `borders` lists
    every country within BORDER_MARGIN_KM and callers must not claim a side when it has more than one."""
    country: str | None
    borders: tuple[str, ...]
    risk: str | None


def locate(lat: float, lon: float) -> Position:
    country = country_at(lat, lon)
    near = {country} if country else set()
    for step in range(8):
        angle = step * math.pi / 4
        dlat = BORDER_MARGIN_KM / 111 * math.cos(angle)
        dlon = BORDER_MARGIN_KM / (111 * max(math.cos(math.radians(lat)), 0.1)) * math.sin(angle)
        other = country_at(lat + dlat, lon + dlon)
        if other:
            near.add(other)
    return Position(country, tuple(sorted(near)), nearby_risk(lat, lon))
