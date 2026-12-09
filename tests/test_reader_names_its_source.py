#!/usr/bin/env python3
"""Tests that every reader of `docs/agents/zen.md` says where a fact came from (`bug-0130`).

zen-config S-014 (`docs/spec/zen-config.md`): a skill that finds a fact by its own discovery,
rather than reading it from `docs/agents/zen.md`, says so in one line of its reply. The four
skills that read the file are `spec-author`, `new-quest`, `grill` and `domain-language`.
`domain-language` lost its sentence in `feat-0091`'s landing-review fix round (`e9775bf`), and
nothing caught it, because nothing tested the text. This file is that test.

**These are structural assertions over the skill's prose, and that is a real bound.** A skill
body is instructions to a model, so a test can assert the instruction is present and cannot
assert a model obeyed it. The precedent is `test_systematic_debugging.py`, which states the
same bound. Each assertion is scoped to the section of the skill that reads the setup file,
located by its heading, so a phrase that drifts into an unrelated section does not satisfy it,
and a missing heading fails loudly rather than passing over an empty string.

Standard library only, matching the rest of `tests/`.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS = REPO_ROOT / ".agents" / "skills"

# Skill -> (heading of the section that reads docs/agents/zen.md, the phrase that tells the
# reader to name the source of a discovered fact). Written out here rather than derived from
# the skills, because an expectation read out of the thing under test proves nothing.
READERS = {
    "spec-author": ("## Where the spec goes", "say when you discovered the location instead"),
    "new-quest": ("## Procedure",
                  "Say once whether each fact came from `docs/agents/zen.md` or from discovery"),
    "grill": ("### 2. Read before you ask", "say which source you used"),
    "domain-language": ("### 1. Find what exists",
                        "Say once whether each fact came from `docs/agents/zen.md` or from "
                        "discovery"),
}


def section(text: str, heading: str) -> str:
    """The text under `heading`, up to the next heading of the same or shallower level.

    Raises when the heading is absent, because a scoped assertion over an empty string passes
    for the wrong reason. HTML comments are removed first: a comment is never rendered, so
    a phrase kept only in one tells the reader nothing (chore-0136).
    """
    lines = re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines()
    level = len(heading) - len(heading.lstrip("#"))
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    except StopIteration:
        raise AssertionError(f"no heading {heading!r}") from None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        candidate = lines[j]
        if candidate.startswith("#"):
            if len(candidate) - len(candidate.lstrip("#")) <= level:
                end = j
                break
    return "\n".join(lines[start + 1:end])


def flat(text: str) -> str:
    """Collapse whitespace, so a sentence wrapped across lines still matches."""
    return re.sub(r"\s+", " ", text)


class TestS014ReaderSaysAFactCameFromDiscovery(unittest.TestCase):
    """S-014: each reader tells the model to say which fact it discovered."""

    def test_each_reader_names_the_source_of_a_discovered_fact(self):
        for skill, (heading, phrase) in READERS.items():
            with self.subTest(skill=skill):
                body = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(flat(phrase), flat(section(body, heading)),
                              f"{skill}: the section {heading!r} no longer tells the reader to "
                              f"say a fact came from discovery (zen-config S-014)")

    def test_a_phrase_inside_an_html_comment_is_not_in_the_section(self):
        # chore-0136: a comment is not rendered, so a reader never sees an instruction kept
        # in one, and a skill that holds the phrase only in a comment must fail S-014.
        for text in ("## H\n\n<!-- say which source you used -->\nbody\n",
                     "## H\n\n<!--\nsay which source you used\n-->\nbody\n"):
            with self.subTest(text=text):
                self.assertNotIn("say which source you used", section(text, "## H"))
                self.assertIn("body", section(text, "## H"))

    def test_section_helper_fails_on_a_missing_heading(self):
        # A check that cannot fail is unchecked: the scoping helper must refuse a heading
        # that is not there rather than return an empty string an assertion could pass over.
        with self.assertRaises(AssertionError):
            section("# Title\n\nbody\n", "## Absent")


if __name__ == "__main__":
    unittest.main()
