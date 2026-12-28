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


    def flat(self, text):
        return ' '.join(text.split())

    def host_bullets(self):
        host = self.section(self.SKILL, '## Host without fresh contexts')
        return [b for b in re.split(r'\n(?=- )', host) if b.startswith('- ')]

    def test_skill_chooses_the_route_before_any_one_context_reading(self):
        bullets = self.host_bullets()
        choice = next((i for i, b in enumerate(bullets) if b.startswith('- **Choose the route first.**')), None)
        self.assertIsNotNone(choice, 'no route choice bullet')
        self.assertEqual(choice, 0, 'route choice must be the first bullet')
        for i, b in enumerate(bullets):
            low = b.lower()
            if 'do the blind plus context double reading' in low or 'return that reading' in low:
                self.assertGreater(i, choice, 'one-context reading instructed before the route choice')
                self.assertTrue(b.startswith('- **Urgent reading in one context.**'), 'one-context reading not limited to urgent readings')
        self.assertTrue('deferred blind reading' in bullets[choice])
        self.assertTrue('urgent' in bullets[choice])

    def test_sealed_file_is_opened_only_after_the_second_reading_is_frozen(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        self.assertTrue('Only after the second reading is frozen, find the sealed first reading' in deferred,
                        'sealed file may be opened before the second reading is frozen')
        self.assertTrue('not to open sealed readings' in deferred, 'later run not told to leave sealed readings closed')

    def test_contaminated_or_non_fresh_second_reading_stays_capped(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        saw = re.search(r'If the later run saw .*?(?=If the later reading|### |$)', deferred)
        self.assertIsNotNone(saw, 'contamination rule missing')
        self.assertTrue('not_blind' in saw.group(0) and 'capped at `tentative`' in saw.group(0), saw.group(0))
        isolation = re.search(r'If the later reading has no `context_id`[^.]*\.', deferred)
        self.assertIsNotNone(isolation, 'missing or same context_id rule missing')
        for phrase in ('same `context_id`', '`context_isolation` other than `fresh`', '`not_blind`', 'capped at `tentative`'):
            with self.subTest(phrase=phrase):
                self.assertTrue(phrase in isolation.group(0), phrase)

    def test_sealed_file_stays_outside_the_case_folder(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        self.assertTrue('outside the case folder' in deferred, 'sealed location not kept outside the case folder')
        self.assertFalse(re.search(r'(?<!outside )(?<!not )inside the case folder', deferred), 'sealed file placed inside the case folder')

    def test_sealed_file_lookup_and_identity_check(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        self.assertTrue('index' in deferred and 'source ID, page and region ID' in deferred, 'no lookup for the sealed file')
        matches = [m.group(0) for m in re.finditer(r'Before comparing[^.]*\.', deferred)]
        self.assertTrue(any(all(k in m for k in ('source ID', 'region ID', 'crop hashes', 'match')) for m in matches),
                        'no source ID, region ID and crop hash check before comparing')

    def test_urgent_one_context_reading_keeps_its_tentative_cap(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        urgent = deferred.split('### Urgent readings', 1)
        self.assertEqual(len(urgent), 2, 'urgent readings subsection missing')
        self.assertTrue('stays capped at `tentative`' in urgent[1], 'urgent one-context cap missing')
        skill = read(self.SKILL)
        result = self.flat(next(line for line in skill.splitlines() if 'What it does to the result' in line))
        self.assertTrue('its highest confidence is tentative' in result, 'SKILL fallback cap missing')

    def test_queue_handoff_finishes_the_first_job_and_names_reread_cases(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        self.assertTrue('Finish the first job before' in deferred, 'first job not finished before queueing the second')
        self.assertTrue('full detailed coverage' in deferred and '3 partial attempts' in deferred, 'reread cases incomplete')

    def test_sealed_file_lifecycle(self):
        deferred = self.flat(self.section(self.PROTOCOL, '## Deferred blind reading'))
        self.assertTrue('missing or corrupt' in deferred, 'missing or corrupt sealed file not covered')
        self.assertTrue('remove or retire the sealed file' in deferred, 'sealed file cleanup not covered')

if __name__ == '__main__':
    unittest.main(verbosity=2)
