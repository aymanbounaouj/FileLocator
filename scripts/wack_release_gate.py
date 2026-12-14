"""Report Windows App Certification Kit findings without publishing machine metadata."""
import argparse
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from filelocator.distribution import STORE_NAME, STORE_VERSION


BLOCKED_EXECUTABLES = "Blocked executables"
DOCUMENTATION = "https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-desktop-bridge-app-tests#42-blocked-executables"
PROCESS_FINDING = re.compile(
    r'File (?P<file>[\w./\\+ -]{1,160}) contains a reference to a "Launch Process" related API (?P<api>[\w.!]+)'
    r'|File (?P<binary>[\w./\\+ -]{1,160}) contains a blocked executable reference to "(?P<reference>[\w. -]{1,52})"\.'
)


def summarize(report, exit_code):
    root = ET.parse(report).getroot()
    return {
        "status": root.get("OVERALL_RESULT"),
        "exit_code": exit_code,
        "app_type": root.get("APP_TYPE"),
        "app_name": root.get("APP_NAME"),
        "app_version": root.get("APP_VERSION"),
        "sdk_version": root.get("VERSION"),
        "partial_run": root.get("PARTIAL_RUN"),
        "checks": [
            {"check": t.get("NAME"), "result": t.findtext("RESULT"), "optional": t.get("OPTIONAL"),
             "process_findings": [
                 match.groupdict() for message in t.iter("MESSAGE")
                 if (match := PROCESS_FINDING.fullmatch(message.get("TEXT", "")))
             ] if t.get("NAME") == BLOCKED_EXECUTABLES else []}
            for t in root.iter("TEST")
        ],
    }


def assess(report):
    checks = report.get("checks", [])
    names = {row["check"] for row in checks}
    if (report.get("app_type") != "Centennial" or report.get("app_name") != STORE_NAME
            or report.get("app_version") != STORE_VERSION or report.get("partial_run") != "FALSE"
            or report.get("exit_code") != 0 or report.get("status") not in {"PASS", "WARNING"}
            or BLOCKED_EXECUTABLES not in names or len(names) != len(checks)
            or not any(row["optional"] == "FALSE" for row in checks)):
        raise ValueError("Missing, unsuccessful or mismatched Desktop Bridge certification report")

    blockers = [row["check"] for row in checks if row["result"] != "PASS"
                and not (row["check"] == BLOCKED_EXECUTABLES and row["optional"] == "TRUE"
                         and row["result"] in {"FAIL", "WARNING"})]
    if blockers:
        raise ValueError("Unresolved WACK checks: " + ", ".join(blockers))
    advisory = [row["check"] for row in checks if row["result"] != "PASS"]
    if report["status"] == "WARNING" and not advisory:
        raise ValueError("WACK warning has no identified advisory")
    return advisory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    convert = commands.add_parser("summarize")
    convert.add_argument("xml", type=Path)
    convert.add_argument("output", type=Path)
    convert.add_argument("exit_code", type=int)
    gate = commands.add_parser("assess")
    gate.add_argument("summary", type=Path)
    args = parser.parse_args()
    if args.mode == "summarize":
        args.output.write_text(json.dumps(summarize(args.xml, args.exit_code), indent=2) + "\n", encoding="utf-8")
        return
    report = json.loads(args.summary.read_text(encoding="utf-8-sig"))
    for row in report.get("checks", []):
        print(f"{row['result']:8} {row['check']} (kit optional={row['optional']})")
    try:
        advisory = assess(report)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    for finding in advisory:
        print(f"Advisory: {finding}. {DOCUMENTATION}")
    print("Required certification preflight passed. Microsoft certification is a separate decision.")


if __name__ == "__main__":
    main()
