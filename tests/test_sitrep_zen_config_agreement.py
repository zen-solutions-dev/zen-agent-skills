"""sitrep's copy of the `zen-config` block parser, held to `.quests/validate.py`'s (round 5, F6).

`sitrep.py` restates the block recognition and line grammar of `docs/spec/zen-config.md`
because an installed skill cannot import a repository's validator. Nothing held the two
together until this file. Each row of the table below is one input; both readers are run on
the same file and their verdicts compared.

What "agree" means here: the validator accepts a file when `zen_config_findings()` reports
nothing, and sitrep relies on one when `read_zen_config()` returns its values with no notice.
Where the contract says the two must agree (a block a reader cannot parse is not used, S-022),
they must reach the same verdict, and when both accept, read the same values. Where they
differ by design, the difference is asserted rather than hidden: sitrep ignores a key it does
not know, as the Readers rule of `zen-config` asks of every reader, while the validator
reports it as an error, since the validator's job is the file's whole contract.

test-quality notes: real files in a throwaway directory, read through each module's own
entry point; no part of either parser is mocked. Every input uses only `config_version` and
`base_branch` (a free-text key), so a value-level check (a closed set, a path) never decides a
row: a row tests the parser, not the keys.
"""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SITREP = REPO_ROOT / ".agents" / "skills" / "sitrep" / "scripts" / "sitrep.py"
VALIDATOR = REPO_ROOT / ".quests" / "validate.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sitrep = _load("sitrep_zen_config_agreement", SITREP)
validate = _load("validate_zen_config_agreement", VALIDATOR)


def block(*lines, fence="```", indent=""):
    body = "".join(f"{line}\n" for line in lines)
    return f"{indent}{fence}zen-config\n{body}{indent}{fence}\n"


def page(*parts):
    return "# Agent skills setup\n\nProse for people.\n\n" + "\n".join(parts)


V1 = "config_version: 1"
BASE = "base_branch: developer"

# (name, text, both accept?) where the contract says the two readers must agree.
AGREE = [
    ("a plain block", page(block(V1, BASE)), True),
    ("CRLF line endings", page(block(V1, BASE)).replace("\n", "\r\n"), True),
    ("comments and blank lines in the block", page(block("# setup", V1, "", BASE)), True),
    ("a fence indented by three spaces", page(block(V1, BASE, indent="   ")), True),
    ("a tilde fence", page(block(V1, BASE, fence="~~~")), True),
    ("a quoted value, kept with its quotes", page(block(V1, 'base_branch: "developer"')),
     True),
    ("a single-quoted value", page(block(V1, "base_branch: 'developer'")), True),
    ("an example block inside another fence beside the real one",
     page("````markdown\n" + block(V1, "base_branch: example") + "````\n",
          block(V1, BASE)), True),
    ("the only block inside a backtick fence",
     page("````markdown\n" + block(V1, BASE) + "````\n"), False),
    ("the only block inside a tilde fence",
     page("~~~markdown\n" + block(V1, BASE) + "~~~\n"), False),
    ("a fence indented by four spaces is no fence", page(block(V1, BASE, indent="    ")),
     False),
    ("a newer config_version", page(block("config_version: 2", BASE)), False),
    ("a config_version with a leading zero", page(block("config_version: 01", BASE)), False),
    ("no config_version", page(block(BASE)), False),
    ("a repeated key", page(block(V1, BASE, BASE)), False),
    ("a key with no value", page(block(V1, "base_branch:")), False),
    ("a line that is not key: value", page(block(V1, "base_branch developer")), False),
    ("two blocks", page(block(V1, BASE), block(V1, BASE)), False),
    ("no block", page("No configuration here.\n"), False),
    ("an unclosed block", page(f"```zen-config\n{V1}\n{BASE}\n"), False),
]


class ZenConfigParsersAgreeTests(unittest.TestCase):

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="zen-config-agree-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "docs" / "agents").mkdir(parents=True)

    def read_both(self, text):
        # Bytes, so a CRLF row reaches both readers as CRLF on every operating system.
        (self.root / "docs" / "agents" / "zen.md").write_bytes(text.encode("utf-8"))
        findings = validate.zen_config_findings(self.root)
        values, notice = sitrep.read_zen_config(self.root)
        return findings, values, notice

    def test_both_readers_reach_the_same_verdict_where_the_contract_says_they_must(self):
        for name, text, accepted in AGREE:
            with self.subTest(case=name):
                findings, values, notice = self.read_both(text)
                self.assertEqual(accepted, findings == [], f"validator: {findings}")
                self.assertEqual(accepted, notice is None and bool(values),
                                 f"sitrep: {values!r}, {notice!r}")
                if accepted:
                    expected, _ = validate.parse_zen_config(text)
                    self.assertEqual(expected, values)

    def test_a_quoted_value_keeps_its_quotes_in_both(self):
        text = page(block(V1, 'base_branch: "developer"'))
        _, values, _ = self.read_both(text)
        self.assertEqual('"developer"', values["base_branch"])
        self.assertEqual('"developer"', validate.parse_zen_config(text)[0]["base_branch"])

    def test_an_unknown_key_differs_by_design(self):
        """sitrep ignores a key it does not know (zen-config's Readers rule); the validator
        reports it, because the validator checks the whole contract of the file."""
        findings, values, notice = self.read_both(
            page(block(V1, BASE, "future_key: something")))
        self.assertEqual(["unknown key 'future_key'"], findings)
        self.assertIsNone(notice)
        self.assertEqual("developer", values["base_branch"])


if __name__ == "__main__":
    unittest.main()
