#!/usr/bin/env python3
"""Patch a disassembled Iap2InitInformationMsg.smali for issue #8."""

import argparse
from pathlib import Path
import re


FIELD = "Lcom/tcc/iap2server/Iap2InitInformationMsg;->"
COUNT = f"{FIELD}iAP2LanguageListCnt:I"
LANGUAGES = f"{FIELD}iAP2LanguageName:[Ljava/lang/String;"

ORIGINAL = (
    "const/4 v3, 0x0",
    "const/4 v0, 0x2",
    f"sput v0, {COUNT}",
    f"sget v0, {COUNT}",
    "new-array v0, v0, [Ljava/lang/String;",
    f"sput-object v0, {LANGUAGES}",
    f"sget-object v0, {LANGUAGES}",
    'const-string v1, "en"',
    "aput-object v1, v0, v3",
    f"sget-object v0, {LANGUAGES}",
    "const/4 v1, 0x1",
    'const-string v2, "ko"',
    "aput-object v2, v0, v1",
    f"sput v3, {FIELD}iAP2CurrentLanguage:I",
    "return-void",
)

# Use the literal size already in v0. Both stores then use the local array,
# which is published only after the default languages have been assigned.
FIXED = (
    "const/4 v3, 0x0",
    "const/4 v0, 0x2",
    "new-array v0, v0, [Ljava/lang/String;",
    'const-string v1, "en"',
    "aput-object v1, v0, v3",
    "const/4 v1, 0x1",
    'const-string v2, "ko"',
    "aput-object v2, v0, v1",
    f"sput-object v0, {LANGUAGES}",
    "const/4 v0, 0x2",
    f"sput v0, {COUNT}",
    f"sput v3, {FIELD}iAP2CurrentLanguage:I",
    "return-void",
)


def patch(source):
    method = re.search(
        r"(?m)^\.method private InitSupportLanguage\(\)V\n([\s\S]*?)^\.end method$",
        source,
    )
    if method is None:
        raise ValueError("InitSupportLanguage method not found")
    lines = [line.strip() for line in method[1].splitlines() if line.strip()]
    if not lines or lines[0] != ".registers 5":
        raise ValueError("unexpected InitSupportLanguage register count")
    instructions = tuple(line for line in lines if not line.startswith("."))
    if instructions == FIXED:
        return source
    if instructions != ORIGINAL:
        raise ValueError("unexpected InitSupportLanguage implementation")
    body = "    .registers 5\n\n" + "\n\n".join(f"    {line}" for line in FIXED) + "\n"
    return source[:method.start(1)] + body + source[method.end(1):]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("smali", type=Path)
    parser.add_argument("--check", action="store_true", help="require the patched method")
    args = parser.parse_args()
    source = args.smali.read_text()
    try:
        fixed = patch(source)
    except ValueError as error:
        parser.exit(1, f"{args.smali}: {error}\n")
    if args.check:
        if fixed != source:
            parser.exit(1, f"{args.smali}: initializer still reads shared fields\n")
    elif fixed != source:
        args.smali.write_text(fixed)


if __name__ == "__main__":
    main()
