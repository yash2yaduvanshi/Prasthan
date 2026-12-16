"""Score the reader and the rules on labelled offers:  python -m eval.run [--details]"""
from __future__ import annotations

import os
import sys

os.environ["DOMAIN_LOOKUP"] = "false"  # the same score with or without internet

from app.checks import build_report  # noqa: E402
from app.extraction import read_claims  # noqa: E402

from .offers import DEV, HOLDOUT  # noqa: E402


def score(cases: list[dict]) -> tuple[dict, list[str]]:
    total = {"facts": [0, 0], "results": [0, 0], "decision": [0, 0], "missed_stop": [0, 0], "false_stop": [0, 0]}
    misses = []

    def mark(kind: str, good: bool, note: str) -> None:
        total[kind][0] += good
        total[kind][1] += 1
        if not good:
            misses.append(note)

    for case in cases:
        claims = read_claims(case["text"])
        report = build_report(claims)
        for name, want in case["facts"].items():
            got = getattr(claims, name)
            same = got.lower() == want.lower() if isinstance(want, str) else got == want
            mark("facts", same, f"{case['id']}: {name} read as {got!r}, expected {want!r}")
        statuses = {f.code: f.status for f in reversed(report.findings)}
        for code, want in case["results"].items():
            mark("results", statuses.get(code) == want, f"{case['id']}: {code} is {statuses.get(code)}, expected {want}")
        mark("decision", report.decision == case["decision"], f"{case['id']}: decision {report.decision}, expected {case['decision']}")
        if case["decision"] == "stop":
            total["missed_stop"][1] += 1
            total["missed_stop"][0] += report.decision != "stop"
        else:
            total["false_stop"][1] += 1
            total["false_stop"][0] += report.decision == "stop"
    return total, misses


def main() -> None:
    for name, cases in (("DEV", DEV), ("HOLDOUT", HOLDOUT)):
        total, misses = score(cases)
        print(f"\n{name}: {len(cases)} offers")
        for key, label in (("facts", "Facts read correctly"), ("results", "Checks with the right result"), ("decision", "Right overall decision"),
                           ("missed_stop", "Dangerous offers not stopped"), ("false_stop", "Other offers wrongly stopped")):
            good, count = total[key]
            print(f"  {label:<32}{good}/{count}")
        if "--details" in sys.argv:
            print("\n".join("    " + m for m in misses))


if __name__ == "__main__":
    main()
