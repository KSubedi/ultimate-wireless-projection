#!/usr/bin/env python3
"""Compare two Leafia porting reports offline without printing their values."""

import argparse
from pathlib import Path
import re


HARDWARE = (
    "ro.build.product",
    "ro.board.platform",
    "ro.mobis.onebindir",
)
PROJECTION_APPS = ("HKMC_DiPO", "HKMC_GPM", "Iap2ServerApp", "HKMC_Navi_ExSL")
PROJECTION_CODE = tuple(f"code /system/app/{app}.odex" for app in PROJECTION_APPS)
FINGERPRINT = re.compile(r"(file|code) (/system/[\w./-]+) (?:md5=([a-f0-9]{32})|missing|none)")
API = re.compile(r"api (\w+)=([01])")


def inventory(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "leafia-report 1":
        raise ValueError("expected a Leafia v1 report")

    values = {}
    for raw in lines[1:]:
        line = raw.strip()
        if match := FINGERPRINT.fullmatch(line):
            kind, name, value = match.groups()
            key = f"{kind} {name}"
        elif match := API.fullmatch(line):
            name, value = match.groups()
            key = f"api {name}"
        elif line.startswith("prop ") and "=" in line:
            key, value = line[5:].split("=", 1)
            if key not in HARDWARE:
                continue
        else:
            continue
        if key in values and values[key] != value:
            raise ValueError("report contains conflicting inventory records")
        values[key] = value

    for key in (*HARDWARE, *PROJECTION_CODE):
        if not values.get(key):
            raise ValueError(f"required inventory missing: {key}")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    try:
        first, second = inventory(args.first), inventory(args.second)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")

    differences = sorted(key for key in first.keys() | second.keys()
                         if key not in first or key not in second or first[key] != second[key])
    if differences:
        for key in differences:
            print(f"Different or unreported: {key}")
        return 1
    print(f"Reported firmware and port inventory match ({len(first)} records).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
