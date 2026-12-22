"""Validate paired JUnit reports without copying case names or failure messages."""
import argparse
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET


class InvalidReport(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidReport(message)


def inspect(folder, suite, count, expect_failure, signature):
    xml = folder / (suite + ".xml")
    label = f"{folder.name}/{suite}"
    rc = int((folder / (suite + ".rc")).read_text().strip())
    require(rc == int(expect_failure), f"{label}: wrong process status")
    root = ET.parse(xml).getroot()
    require(root.tag in ("testsuite", "testsuites"), f"{label}: invalid root")
    cases = list(root.iter("testcase"))
    require(len(cases) == count, f"{label}: expected {count}, found {len(cases)}")
    ids = set()
    for i, case in enumerate(cases, 1):
        pos = f"{label} case {i}"
        key = (case.get("classname", ""), case.get("name", ""))
        require(key[1].strip() and key not in ids, f"{pos}: unnamed or duplicate")
        ids.add(key)
        t = float(case.get("time", "0"))
        require(math.isfinite(t) and t >= 0, f"{pos}: invalid duration")
        require(case.get("status", "").lower() not in {"skipped", "disabled", "notrun"},
                f"{pos}: inactive")
        kinds = [node.tag for node in case if node.tag not in
                 {"system-out", "system-err", "properties"}]
        require(kinds == (["failure"] if expect_failure else []),
                f"{pos}: unexpected result")
        if expect_failure and signature:
            failure = case.find("failure")
            detail = failure.get("message", "") + " " + "".join(failure.itertext())
            require(all(s in detail for s in signature), f"{pos}: wrong failure reason")
    for node in root.iter():
        if node.tag not in ("testsuites", "testsuite"):
            continue
        n = sum(1 for _ in node.iter("testcase"))
        totals = dict(tests=n, failures=n if expect_failure else 0,
                      errors=0, skipped=0, disabled=0)
        for attr, expected in totals.items():
            if attr in node.attrib:
                require(int(node.get(attr)) == expected, f"{label}: inconsistent {attr}")
    return ids


def audit(path, rounds, base, new, signature=()):
    require(min(rounds, base, new) > 0, "all counts must be positive")
    expected = {}
    for n in range(1, rounds + 1):
        for role in ("clean", "reference"):
            folder = path / (role if n == 1 else role + str(n))
            for suite, count in (("base", base), ("new", new)):
                fail = role == "clean" and suite == "new"
                ids = inspect(folder, suite, count, fail, signature)
                require(expected.setdefault(suite, ids) == ids,
                        f"{folder.name}/{suite}: test identities changed")
            require(expected["base"].isdisjoint(expected["new"]), "test suites overlap")
    return 2 * rounds * (base + new)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    for field in ("rounds", "base", "new"):
        p.add_argument("--" + field, type=int, required=True)
    p.add_argument("--contains", action="append", default=[],
                   help="required substring in each expected failure, repeatable")
    a = p.parse_args()
    try:
        total = audit(a.folder, a.rounds, a.base, a.new, a.contains)
    except (ValueError, OSError, ET.ParseError) as exc:
        print("FAIL", exc if isinstance(exc, InvalidReport) else type(exc).__name__,
              file=sys.stderr)
        sys.exit(1)
    print(f"PASS {a.rounds} paired rounds, {total} outcomes")
