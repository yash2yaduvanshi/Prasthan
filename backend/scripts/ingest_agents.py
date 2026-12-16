"""Convert the Ministry of External Affairs "Active RA" PDF into the JSON registry the app uses.

Usage:
    python scripts/ingest_agents.py ACTIVE.pdf [STATE.pdf ...] -o data/agents.json.gz

Get the current PDFs from https://mea.gov.in/overseas-employment.htm
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pdfplumber

EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
AS_ON = re.compile(r"as on\s+(\d{2})-(\d{2})-(\d{4})", re.I)


def flat(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def digits(value: str) -> str:
    """Last ten digits, which is how Indian numbers are compared."""
    only = re.sub(r"\D", "", value)
    return only[-10:] if len(only) >= 10 else ""


def parse_row(row: list[str | None]) -> dict | None:
    if len(row) < 8 or not re.fullmatch(r"RA\d+", flat(row[1]).replace(" ", "")):
        return None
    # "AUTH-SIGN:" is sometimes split across lines as "AUTH- SIGN:".
    name, _, signatory = re.sub(r"AUTH-\s*SIGN\s*:", "AUTH-SIGN:", flat(row[2])).partition("AUTH-SIGN:")
    # Cells wrap mid-token ("bsopb-\nbih@gov.in"), so contacts are read with line breaks removed.
    raw = row[5] or ""
    fields = [f.strip() for f in raw.split(";")]
    emails: list[str] = []
    phones: list[str] = []
    for field in fields[1:]:
        joined = re.sub(r"\s+", "", field)
        if "@" in joined and "Office" not in field:
            emails += [m.lower() for m in EMAIL.findall(joined)]
        elif joined and re.fullmatch(r"[\d+\-()/,.]+", joined):
            number = digits(joined)
            if number:
                phones.append(number)
    return {
        "raid": flat(row[1]).replace(" ", ""),
        "name": name.strip(" ;"),
        "signatory": signatory.strip(" ;"),
        "state": flat(row[3]).title(),
        "district": flat(row[4]).title(),
        "rc": re.sub(r"\s+", "", fields[0]) if fields else "",
        "emails": sorted(set(emails)),
        "phones": sorted(set(phones)),
        "status": flat(row[6]),
        "website": re.sub(r"\s+", "", row[7] or ""),
    }


def parse_pages(args: tuple[str, int, int]) -> list[dict]:
    path, start, stop = args
    out = []
    with pdfplumber.open(path, pages=list(range(start + 1, stop + 1))) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                out += [r for r in map(parse_row, table) if r]
            page.close()
    return out


def parse_pdf(path: str, workers: int) -> tuple[list[dict], str]:
    with pdfplumber.open(path) as pdf:
        total = len(pdf.pages)
        found = AS_ON.search(pdf.pages[0].extract_text() or "")
    as_on = "-".join(reversed(found.groups())) if found else ""
    chunks = [(path, i, min(i + 20, total)) for i in range(0, total, 20)]
    with ProcessPoolExecutor(workers) as pool:
        rows = [row for part in pool.map(parse_pages, chunks) for row in part]
    return rows, as_on


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", nargs="+")
    parser.add_argument("-o", "--out", default="data/agents.json.gz")
    parser.add_argument("-w", "--workers", type=int, default=2)
    args = parser.parse_args()
    agents: dict[str, dict] = {}
    dates = []
    for pdf in args.pdfs:
        rows, as_on = parse_pdf(pdf, args.workers)
        dates.append(as_on)
        agents.update({r["raid"]: r for r in rows})
        print(f"{Path(pdf).name}: {len(rows)} agents, as on {as_on}")
    payload = {
        "source": "Ministry of External Affairs, Government of India",
        "source_url": "https://mea.gov.in/overseas-employment.htm",
        "as_on": min(d for d in dates if d),
        "agents": sorted(agents.values(), key=lambda a: int(a["raid"][2:])),
    }
    with gzip.open(args.out, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)
    print(f"Wrote {len(agents)} agents to {args.out}")


if __name__ == "__main__":
    main()
