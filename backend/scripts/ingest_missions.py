"""Convert the official "Emergency Contact Numbers of Indian Missions" page into JSON.

Save https://www.mea.gov.in/emergency-no-missionspost as HTML, then run:
    python scripts/ingest_missions.py page.html -o data/missions.json --checked 2026-12-16
"""
from __future__ import annotations

import argparse
import html
import json
import re

RENAME = {
    "U.A.E.": "United Arab Emirates",
    "Russian Federation": "Russia",
    "Lao PDR": "Laos",
    "U.S.A.": "United States of America",
    "U.K.": "United Kingdom",
}


def cells(row: str) -> list[str]:
    found = re.findall(r"(?s)<t[dh].*?</t[dh]>", row)
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip() for c in found]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page")
    parser.add_argument("-o", "--out", default="data/missions.json")
    parser.add_argument("--checked", required=True, help="date the page was saved, YYYY-MM-DD")
    args = parser.parse_args()
    page = open(args.page, encoding="utf-8", errors="ignore").read()
    country, missions = "", []
    for row in map(cells, re.findall(r"(?s)<tr.*?</tr>", page)):
        if row and row[0].rstrip(".").isdigit() and len(row) > 1:
            country = RENAME.get(row[1], row[1])
            row = row[2:]
        if len(row) == 4 and country and row[0] != "Sr. No.":
            post, phone, mobile, email = row
            missions.append({"country": country, "post": post, "phone": phone, "mobile": mobile,
                             "email": email.replace(" @", "@").replace(" .", ".")})
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"source": "Ministry of External Affairs, emergency contact numbers of Indian missions",
                   "source_url": "https://www.mea.gov.in/emergency-no-missionspost",
                   "checked": args.checked, "missions": missions}, fh, ensure_ascii=False, indent=1)
    print(len(missions), "missions in", len({m["country"] for m in missions}), "countries")


if __name__ == "__main__":
    main()
