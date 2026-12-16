#!/usr/bin/env python3
"""Checks for the new-person bootstrap skill: card, variants, source order, stop rules and the Portugal reference."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "genealogy-new-person-bootstrap"
SKILL = SKILL_DIR / "SKILL.md"
PORTUGAL = SKILL_DIR / "references" / "portugal.md"
ROUTING = ROOT / "skills" / "genealogy-mode" / "references" / "skill-routing.md"

SOURCE_TYPES = (
    "indexed record databases",
    "parish and civil scans",
    "diocesan and court processes",
    "newspapers",
    "printed genealogies",
    "encyclopedias",
    "user trees",
    "military",
    "emigration",
    "cemeteries",
    "gazetteers",
)

VARIANT_MARKERS = (
    "ph/f",
    "th/t",
    "y/i",
    "z/s",
    "doubled letters",
    "particles",
    "abbreviations",
    "accent-free",
)

CARD_MARKERS = (
    "name as read",
    "approximate dates",
    "place",
    "spouse",
    "parents",
    "occupation",
    "source",
)

REGISTRY_FIELDS = (
    "id",
    "name",
    "url",
    "record_types",
    "access.route",
    "access.cost",
    "query.method",
    "query.how",
)


def text(path):
    return path.read_text(encoding="utf-8")


class NewPersonBootstrap(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SKILL.is_file(), "genealogy-new-person-bootstrap/SKILL.md is missing")
        self.skill = text(SKILL)
        start = self.skill.find("## Procedure")
        end = self.skill.find("## Output contract")
        self.assertGreater(start, -1)
        self.assertGreater(end, start)
        self.procedure = self.skill[start:end]

    def test_frontmatter_name_matches_the_folder(self):
        self.assertRegex(self.skill, r"(?m)^name: genealogy-new-person-bootstrap$")

    def test_person_card_lists_required_facts(self):
        lower = self.skill.lower()
        self.assertIn("person card", lower)
        for marker in CARD_MARKERS:
            with self.subTest(card=marker):
                self.assertIn(marker, lower)

    def test_name_variants_are_generated_once(self):
        lower = self.skill.lower()
        self.assertRegex(lower, r"name variants")
        self.assertRegex(lower, r"once")
        for marker in VARIANT_MARKERS:
            with self.subTest(variant=marker):
                self.assertIn(marker, lower)

    def test_source_types_appear_in_the_specified_order(self):
        lower = self.procedure.lower()
        positions = []
        for name in SOURCE_TYPES:
            pos = lower.find(name)
            self.assertNotEqual(pos, -1, f"missing source type: {name}")
            positions.append(pos)
        self.assertEqual(positions, sorted(positions))

    def _source_item(self, name):
        lower = self.procedure.lower()
        start = lower.find(name)
        self.assertNotEqual(start, -1, f"missing source type: {name}")
        later = [lower.find(other, start + len(name)) for other in SOURCE_TYPES if other != name]
        later = [pos for pos in later if pos != -1]
        end = min(later) if later else len(lower)
        return lower[start:end]

    def test_each_source_type_has_a_stop_rule(self):
        for name in SOURCE_TYPES:
            chunk = self._source_item(name)
            with self.subTest(source=name):
                self.assertRegex(chunk, r"stop (when|after|if|once|here)")
                for other in SOURCE_TYPES:
                    if other == name:
                        continue
                    self.assertNotIn(other, chunk, f"{name} chunk leaked into {other}")

    def test_match_rule_requires_dates_and_places(self):
        lower = self.skill.lower()
        self.assertRegex(lower, r"match rule")
        self.assertRegex(lower, r"dates and places")
        self.assertRegex(lower, r"\blead")

    def test_every_source_tried_is_recorded_including_nothing_found(self):
        lower = self.skill.lower()
        self.assertIn("nothing found", lower)
        self.assertRegex(lower, r"every source tried|record every source")

    def test_skill_body_stays_generic(self):
        # Country portals belong in the per-country reference, not the skill body.
        self.assertNotRegex(self.skill, r"Digitarq|FamilySearch|Geneall|Hemeroteca")

    def test_example_is_marked_fictional(self):
        example = self.skill.split("## Example", 1)[1]
        self.assertRegex(example, r"(?i)fictional|synthetic|made-up|made up")

    def test_portugal_reference_is_linked_and_structured(self):
        self.assertTrue(PORTUGAL.is_file(), "references/portugal.md is missing")
        skill_links = re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", self.skill)
        self.assertTrue(any(link.endswith("references/portugal.md") for link in skill_links),
                        "SKILL.md must link the Portugal reference")
        body = text(PORTUGAL)
        for field in REGISTRY_FIELDS:
            with self.subTest(field=field):
                self.assertIn(field, body)
        self.assertRegex(body, r"(?i)spelling")

    def test_routing_table_includes_the_skill(self):
        table = text(ROUTING)
        self.assertIn("genealogy-new-person-bootstrap", table)
        self.assertRegex(table.lower(), r"first search pass|newly added person|new person")


if __name__ == "__main__":
    unittest.main()
