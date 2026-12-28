#!/usr/bin/env python3
"""Instruction checks for quick reading scope and four-method manuscript reading."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
unittest.TestCase.maxDiff = 0
unittest.TestCase.longMessage = False
SKILLS = ROOT / 'skills'


def read(rel):
    return (SKILLS / rel).read_text(encoding='utf-8')


class QuickReadingScope(unittest.TestCase):
    def test_first_answer_does_not_end_the_entry(self):
        text = read('genealogy-transcribe-quick/SKILL.md')
        self.assertTrue('Finding the requested name or date does not complete the sweep' in text, 'first-hit rule missing')
        self.assertTrue('## Target-entry completion checklist' in text, 'checklist missing')

    def test_checklist_covers_both_parties_witnesses_and_margins(self):
        text = read('genealogy-transcribe-quick/SKILL.md').split('## Target-entry completion checklist', 1)[-1]
        for field in ('all principals', 'witnesses', 'margins', 'both spouses and both sets of parents', 'not yet inspected'):
            with self.subTest(field=field):
                self.assertTrue(field in text, field)


class FourMethodReading(unittest.TestCase):
    BRIEFS = ('stroke-analysis.md', 'same-hand.md', 'line-recognition.md', 'context-decoding.md')

    def test_each_method_has_its_own_brief(self):
        for name in self.BRIEFS + ('common-contract.md', 'research-basis.md', 'packet-helper.md'):
            with self.subTest(brief=name):
                self.assertTrue((SKILLS / 'genealogy-read-manuscripts/references' / name).is_file())
        self.assertTrue((SKILLS / 'genealogy-read-manuscripts/scripts/method_packets.py').is_file())

    def test_skill_lists_four_methods(self):
        text = read('genealogy-read-manuscripts/SKILL.md')
        self.assertEqual(re.findall(r'^\| \*\*([ABCD]):', text, re.M), list('ABCD'))

    def test_agreement_is_not_confidence(self):
        text = read('genealogy-read-manuscripts/SKILL.md')
        self.assertTrue('Do not call 4/4 a probability' in text, 'vote-count rule missing')
        self.assertTrue('Assign confidence from legibility' in text, 'evidence rule missing')
        self.assertTrue('four distinct handwriting methods' in read('genealogy-transcribe-detailed/SKILL.md').split('---', 2)[1], 'detailed description')


    def test_quick_read_rule_names_the_method_ids(self):
        rule = next(line for line in read('genealogy-read-manuscripts/SKILL.md').splitlines()
                    if 'When a quick read already happened in this context' in line)
        for value in ('`not_blind`', '`context`', '`context_isolation=shared`'):
            with self.subTest(value=value):
                self.assertTrue(value in rule, value)


class DeferredBlindReading(unittest.TestCase):
    SKILL = 'genealogy-read-manuscripts/SKILL.md'
    PROTOCOL = 'genealogy-read-manuscripts/references/protocol.md'

    def section(self, rel, heading):
        text = read(rel)
        self.assertTrue(heading in text, heading + ' missing from ' + rel)
        body = text.split(heading, 1)[1]
        return body.split('\n## ', 1)[0]

    def test_skill_offers_the_deferred_route_on_hosts_without_fresh_contexts(self):
        host = self.section(self.SKILL, '## Host without fresh contexts')
        self.assertTrue('deferred blind reading' in host, 'deferred route missing from host section')
        self.assertTrue('protocol.md#deferred-blind-reading' in host, 'link to deferred section missing')

    def test_protocol_documents_where_the_first_reading_is_sealed(self):
        deferred = self.section(self.PROTOCOL, '## Deferred blind reading')
        for phrase in ('sealed', 'later run', 'frozen', 'tentative', '`blind`'):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in deferred, phrase)

    def test_protocol_example_records_both_deferred_readings_as_blind(self):
        deferred = self.section(self.PROTOCOL, '## Deferred blind reading')
        lines = re.findall(r'^reading_method: .+$', deferred, re.M)
        self.assertTrue(lines, 'no reading_method example for the deferred route')
        for line in lines:
            ids = re.findall(r'method_id=(\w+)', line)
            self.assertEqual(ids, ['blind', 'blind'], line)
            contexts = re.findall(r'context_id=([^,;]+)', line)
            self.assertEqual(len(set(contexts)), 2, 'deferred readings need different context IDs')

    def test_completed_deferred_reading_is_not_capped_at_tentative(self):
        deferred = self.section(self.PROTOCOL, '## Deferred blind reading')
        self.assertTrue('visually_supported' in deferred, 'deferred route must allow the usual confidence levels')
        skill = read(self.SKILL)
        result = next(line for line in skill.splitlines() if 'What it does to the result' in line)
        self.assertTrue('deferred blind reading' in result, 'fallback cap does not name the deferred route')

    def test_one_context_fallback_stays_for_urgent_readings(self):
        deferred = self.section(self.PROTOCOL, '## Deferred blind reading')
        self.assertTrue('urgent' in deferred, 'urgent fallback not addressed')

if __name__ == '__main__':
    unittest.main(verbosity=2)
