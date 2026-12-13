"""Find flaky tests in JUnit XML reports from several CI runs. Standard library only."""
import random
import xml.etree.ElementTree as ET
from collections import defaultdict


def outcomes(xml_text):
    """Yield (test id, 'pass' | 'fail') for every testcase in one JUnit XML report."""
    for case in ET.fromstring(xml_text).iter("testcase"):
        failed = case.find("failure") is not None or case.find("error") is not None
        yield f'{case.get("classname")}.{case.get("name")}', "fail" if failed else "pass"


def triage(reports):
    """reports: [(commit_sha, xml_text)]. Flaky = passed AND failed on the same commit."""
    seen = defaultdict(lambda: defaultdict(list))
    for sha, xml_text in reports:
        for test, result in outcomes(xml_text):
            seen[test][sha].append(result)
    flaky, broken = [], []
    for test, by_sha in sorted(seen.items()):
        mixed = [sha for sha, r in by_sha.items() if len(set(r)) == 2]
        if mixed:
            flaky.append((test, len(mixed), len(by_sha)))
        broken += [(test, sha) for sha, r in by_sha.items() if set(r) == {"fail"}]
    return sorted(flaky, key=lambda row: -row[1]), broken


def stand_in_report(sha, rng):
    """A local stand-in for one CI run's JUnit XML (no real CI wired in yet)."""
    fail_odds = {"test_login": 0.0, "test_search": 0.15, "test_payment_timeout": 0.35,
                 "test_cart_total": 1.0 if sha == "c3" else 0.0, "test_logout": 0.0}
    suite = ET.Element("testsuite", name="shop")
    for name, odds in fail_odds.items():
        case = ET.SubElement(suite, "testcase", classname="shop", name=name)
        if rng.random() < odds:
            ET.SubElement(case, "failure", message="assertion failed")
    return ET.tostring(suite, encoding="unicode")


if __name__ == "__main__":
    rng = random.Random(7)
    reports = [(sha, stand_in_report(sha, rng)) for sha in ("c1", "c2", "c3") for _ in range(4)]
    flaky, broken = triage(reports)
    print(f"reports read: {len(reports)} (3 commits x 4 runs)")
    for test, mixed, commits in flaky:
        print(f"FLAKY  {test}: passed and failed on the same commit in {mixed} of {commits} commits")
    for test, sha in broken:
        print(f"BROKEN {test}: failed every run on {sha} (a real bug, do not quarantine)")
    print("quarantine list:", ", ".join(t for t, _, _ in flaky) or "none")
