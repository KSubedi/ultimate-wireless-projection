#!/usr/bin/env python3
"""Check the iAP2 default-language patcher against synthetic smali only.

tools/patch-iap2-language.py rewrites InitSupportLanguage so it builds the default language
array, fills it, and publishes it only once it is complete.

The stock method reads iAP2LanguageName back out of the class before each write. A concurrent
swap of that field — readFromParcel installs an array sized from a Parcel count — leaves the
second write indexing a zero-length array, and the app dies on the disconnect path with
ArrayIndexOutOfBoundsException: length=0; index=1 (issue #8).

No manufacturer files: the stock method below is the shape the tool expects, taken from the EV6
build that produced the crash. It is here so a change to that shape fails loudly rather than
being patched blind.
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "patch-iap2-language.py"
FIELD = "Lcom/tcc/iap2server/Iap2InitInformationMsg;->"
COUNT = f"{FIELD}iAP2LanguageListCnt:I"
LANGUAGES = f"{FIELD}iAP2LanguageName:[Ljava/lang/String;"
CURRENT = f"{FIELD}iAP2CurrentLanguage:I"

# The stock initializer, instruction for instruction.
STOCK = (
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
    f"sput v3, {CURRENT}",
    "return-void",
)

READS = ("sget", "sget-object")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def smali(insns=STOCK, registers=5):
    body = "\n".join("    " + i for i in insns)
    return (
        ".class public Lcom/tcc/iap2server/Iap2InitInformationMsg;\n"
        ".super Ljava/lang/Object;\n"
        "\n"
        ".method private InitSupportLanguage()V\n"
        f"    .registers {registers}\n"
        "\n"
        f"{body}\n"
        ".end method\n"
        "\n"
        ".method public static kept()V\n"
        "    .registers 1\n"
        "\n"
        "    return-void\n"
        ".end method\n"
    )


class PatchIap2LanguageTest(unittest.TestCase):
    def setUp(self):
        self.tool = load("patch_iap2_language", TOOL)
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, text):
        path = self.tmp / "Iap2InitInformationMsg.smali"
        path.write_text(text)
        return path

    def cli(self, path, *args):
        return subprocess.run(
            [sys.executable, str(TOOL), str(path), *args],
            capture_output=True, text=True,
        )

    def instructions(self, text):
        body = text.split(".method private InitSupportLanguage()V", 1)[1]
        body = body.split(".end method", 1)[0]
        return [line.strip() for line in body.splitlines()
                if line.strip() and not line.strip().startswith(".")]

    def shared_reads(self, text):
        return [i for i in self.instructions(text)
                if i.split()[0] in READS and "iAP2Language" in i]

    def test_patch_drops_the_reads_of_the_shared_fields(self):
        self.assertEqual([], self.shared_reads(self.tool.patch(smali())))

    def test_array_is_published_only_once_it_is_complete(self):
        insns = self.instructions(self.tool.patch(smali()))
        store = insns.index(f"sput-object v0, {LANGUAGES}")
        self.assertLess(insns.index("aput-object v1, v0, v3"), store)
        self.assertLess(insns.index("aput-object v2, v0, v1"), store)
        self.assertIn(f"sput v0, {COUNT}", insns)
        self.assertIn(f"sput v3, {CURRENT}", insns)

    def test_second_run_changes_nothing(self):
        once = self.tool.patch(smali())
        self.assertEqual(once, self.tool.patch(once))

    def test_only_the_initializer_body_is_rewritten(self):
        source = smali()
        patched = self.tool.patch(source)
        head = source.split(".method private InitSupportLanguage()V", 1)[0]
        tail = source.split(".end method", 1)[1]
        self.assertTrue(patched.startswith(head))
        self.assertTrue(patched.endswith(tail))
        self.assertIn(".method public static kept()V", patched)

    def test_check_fails_on_the_stock_method(self):
        self.assertNotEqual(0, self.cli(self.write(smali()), "--check").returncode)

    def test_check_passes_once_patched(self):
        path = self.write(smali())
        self.assertEqual(0, self.cli(path).returncode)
        self.assertEqual([], self.shared_reads(path.read_text()))
        self.assertEqual(0, self.cli(path, "--check").returncode)

    def test_unexpected_register_count_is_rejected(self):
        result = self.cli(self.write(smali(registers=6)))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("register count", result.stderr)

    def test_unexpected_implementation_is_rejected(self):
        changed = list(STOCK)
        changed[0] = "const/4 v3, 0x1"
        result = self.cli(self.write(smali(changed)))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("implementation", result.stderr)


if __name__ == "__main__":
    unittest.main()
