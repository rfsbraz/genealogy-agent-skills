#!/usr/bin/env python3
"""Synthetic regression checks for review controls and offline discovery helpers."""
from datetime import date
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/genealogy-mode/scripts'))
from case_tools import validate_case
from gps_review import evidence_digest

spec = importlib.util.spec_from_file_location('country_tools', ROOT / 'skills/genealogy-origin-source-discovery/scripts/country_tools.py')
COUNTRY = importlib.util.module_from_spec(spec); spec.loader.exec_module(COUNTRY)


def reviewed_case():
    case = json.loads((ROOT / 'skills/genealogy-mode/assets/case-template.json').read_text())
    case['sources'] = [{'id': 'S1', 'title': 'Synthetic register, fixture only', 'source_type': 'original', 'derived_from': []}]
    case['citations'] = [{'id': 'C1', 'source_id': 'S1', 'locator': 'p. 1, entry 4', 'text': 'Synthetic Archive, register TEST, p. 1, entry 4; supplied fixture image.'}]
    case['observations'] = [{'id': 'O1', 'source_id': 'S1', 'citation_id': 'C1', 'locator': 'p. 1, entry 4', 'statement': 'Synthetic event statement.', 'uncertainty': 'Fixture text is supplied; no image reading tested.'}]
    case['searches'] = [{'id': 'SR1', 'question_id': 'Q-1', 'target': 'Synthetic collection', 'method': 'Supplied fixture review', 'coverage': 'All supplied fixture material, p. 1', 'outcome': 'found'}]
    conclusion = {'id': 'K1', 'question_id': 'Q-1', 'claim': 'Synthetic claim for validator testing only.', 'status': 'supported', 'observation_ids': ['O1'], 'rationale': 'Synthetic reviewer judgment; not a real genealogy conclusion.', 'depends_on': []}
    case['conclusions'] = [conclusion]
    conclusion['gps_review'] = {
        'version': '1.0', 'decision': 'ready', 'evidence_digest': evidence_digest(case),
        'reviewer': {'id': 'synthetic-test-reviewer', 'kind': 'agent'}, 'reviewed_on': '2026-10-17',
        'research': {'status': 'met', 'summary': 'All synthetic fixture avenues assessed.', 'search_ids': ['SR1'], 'coverage': [{'record_family': 'synthetic', 'jurisdiction': 'fictional', 'period': 'fixture period', 'disposition': 'searched', 'material': True, 'search_ids': ['SR1'], 'rationale': 'All supplied fixture material inspected.'}], 'remaining_gaps': []},
        'citations': {'status': 'met', 'summary': 'Fixture locator checked.', 'citation_ids': ['C1']},
        'analysis': {'status': 'met', 'summary': 'Synthetic test reasoning only.', 'observation_ids': ['O1'], 'hypothesis_ids': [],
                     'source_assessments': [{'source_id': 'S1', 'form': 'original', 'informant_assessment': 'Synthetic informant.', 'independence_group': 'S1', 'rationale': 'One supplied source.'}],
                     'information_assessments': [{'observation_id': 'O1', 'information_quality': 'primary', 'evidence_relevance': 'direct', 'rationale': 'Explicit synthetic statement.'}]},
        'conflicts': {'status': 'met', 'summary': 'No conflicts in supplied synthetic fixture.', 'items': []},
        'writing': {'status': 'met', 'summary': 'Synthetic reasoning recorded.', 'form': 'statement', 'text': 'This fixture exercises validation, not historical accuracy.', 'reopen_when': 'Any new source or corrected observation.'}}
    return case


class GPSChecks(unittest.TestCase):
    def test_complete_review_record(self):
        self.assertEqual(validate_case(reviewed_case()), [])

    def test_all_five_elements_required(self):
        for element in ('research', 'citations', 'analysis', 'conflicts', 'writing'):
            case = reviewed_case(); case['conclusions'][0]['gps_review'][element]['status'] = 'open'
            self.assertTrue(validate_case(case), element)

    def test_new_case_blocks_unreviewed_acceptance(self):
        case = reviewed_case(); del case['conclusions'][0]['gps_review']
        self.assertTrue(validate_case(case))

    def test_working_lead_can_be_saved(self):
        case = reviewed_case(); case['conclusions'][0]['status'] = 'provisional'; del case['conclusions'][0]['gps_review']
        self.assertEqual(validate_case(case), [])

    def test_legacy_is_readable_but_strict_check_flags_review(self):
        case = reviewed_case(); case['schema_version'] = '1.0'; del case['conclusions'][0]['gps_review']
        self.assertEqual(validate_case(case), [])
        self.assertTrue(validate_case(case, gps=True))

    def test_changed_source_invalidates_review(self):
        case = reviewed_case(); case['sources'][0]['title'] = 'Corrected source'
        self.assertTrue(any('stale' in e for e in validate_case(case)))

    def test_checkpoint_does_not_invalidate_review(self):
        case = reviewed_case(); case['revision'] += 1; case['checkpoint']['next_action'] = 'Resume tomorrow'
        self.assertEqual(validate_case(case), [])

    def test_material_conflict_blocks(self):
        case = reviewed_case(); review = case['conclusions'][0]['gps_review']
        review['conflicts']['items'] = [{'description': 'Conflicting parent name', 'observation_ids': ['O1'], 'material': True, 'status': 'open', 'rationale': 'Not yet resolved.'}]
        self.assertTrue(any('material conflict' in e for e in validate_case(case)))

    def test_material_gap_blocks(self):
        case = reviewed_case(); case['conclusions'][0]['gps_review']['research']['remaining_gaps'] = [{'description': 'Decisive unread page', 'material': True, 'next_action': 'Read the page.'}]
        self.assertTrue(any('material evidence gaps' in e for e in validate_case(case)))

    def test_partial_search_cannot_count_as_complete(self):
        case = reviewed_case(); case['searches'][0]['outcome'] = 'partial'
        case['conclusions'][0]['gps_review']['evidence_digest'] = evidence_digest(case)
        self.assertTrue(any('incomplete search' in e for e in validate_case(case)))

    def test_missing_full_citation_blocks(self):
        case = reviewed_case(); del case['citations'][0]['text']
        case['conclusions'][0]['gps_review']['evidence_digest'] = evidence_digest(case)
        self.assertTrue(any('full citation text' in e for e in validate_case(case)))

    def test_missing_information_assessment_blocks(self):
        case = reviewed_case(); case['conclusions'][0]['gps_review']['analysis']['information_assessments'] = []
        self.assertTrue(validate_case(case))

    def test_negative_evidence_requires_basis(self):
        case = reviewed_case(); case['conclusions'][0]['gps_review']['analysis']['information_assessments'][0]['evidence_relevance'] = 'negative'
        self.assertTrue(any('negative evidence' in e for e in validate_case(case)))

    def test_recorded_alternative_cannot_be_omitted(self):
        case = reviewed_case(); case['hypotheses'] = [{'id': 'H1', 'question_id': 'Q-1', 'explanation': 'Another identity', 'status': 'provisional', 'support_ids': [], 'counterevidence_ids': ['O1']}]
        case['conclusions'][0]['gps_review']['evidence_digest'] = evidence_digest(case)
        self.assertTrue(any('omits recorded alternatives' in e for e in validate_case(case)))

    def test_unknown_review_field_rejected(self):
        case = reviewed_case(); case['conclusions'][0]['gps_review']['ignore_conflicts'] = True
        self.assertTrue(any('unexpected property' in e for e in validate_case(case)))

    def test_whitespace_is_not_reasoning(self):
        case = reviewed_case(); case['conclusions'][0]['gps_review']['writing']['text'] = '  '
        self.assertTrue(validate_case(case))


class CountryChecks(unittest.TestCase):
    def test_catalogue_integrity(self):
        self.assertEqual(COUNTRY.validate(), [])
        self.assertEqual(len(COUNTRY.index()['countries']), 14)

    def test_alias_and_accent_lookup(self):
        self.assertEqual(COUNTRY.lookup('México')['code'], 'MX')
        self.assertEqual(COUNTRY.lookup('UK')['code'], 'GB')

    def test_portugal_roles(self):
        entries = {s['id']: s for s in COUNTRY.lookup('PT')['sources']}
        self.assertEqual(entries['PT-CRAV']['kind'], 'request_service')
        self.assertEqual(entries['PT-DIGITARQ']['kind'], 'catalogue')
        self.assertEqual(entries['PT-ANTT']['kind'], 'repository')
        self.assertEqual(entries['PT-IRN']['kind'], 'civil_authority')

    def test_unknown_country_continues_discovery(self):
        result = COUNTRY.plan('Angola', place='Luanda')
        self.assertEqual(result['status'], 'discovery_required')
        self.assertEqual(result['sources'], [])
        self.assertGreater(len(result['next_steps']), 0)

    def test_country_input_is_not_a_file_path(self):
        self.assertIsNone(COUNTRY.lookup('../../case'))

    def test_default_shortlist_and_unverified_coverage(self):
        result = COUNTRY.plan('Portugal')
        self.assertEqual(len(result['sources']), 3)
        self.assertTrue(all(s['coverage_status'] == 'not_assessed_for_person' for s in result['sources']))

    def test_old_entry_and_notice_prompt_refresh(self):
        self.assertTrue(all(s['refresh_due'] for s in COUNTRY.plan('Portugal', today=date(2027, 10, 17))['sources']))
        self.assertTrue(COUNTRY.plan('Brazil')['sources'][1]['refresh_due'])


class FrontDoorChecks(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'genealogy.py'), *args], capture_output=True, text=True)

    def test_start_status_check_and_resume_data_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / 'case.json')
            self.assertEqual(self.run_cli('start', '--question', 'Who were Ana’s parents?', '--out', target).returncode, 0)
            before = Path(target).read_bytes()
            result = self.run_cli('status', target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('no conclusion recorded', result.stdout)
            self.assertEqual(self.run_cli('check', target).returncode, 0)
            self.assertEqual(Path(target).read_bytes(), before)
            self.assertEqual(self.run_cli('start', '--question', 'Overwrite?', '--out', target).returncode, 2)

    def test_country_leads_and_fallback(self):
        self.assertIn('Digitarq', self.run_cli('sources', 'Portugal').stdout)
        self.assertIn('No starter profile yet', self.run_cli('sources', 'Angola').stdout)


class SourceFilterChecks(unittest.TestCase):
    """Sources filters either change the result or say plainly what they do."""
    FAMILIES = ['civil', 'household', 'institutional', 'legal', 'migration', 'military', 'press', 'religious']

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'genealogy.py'), *args], capture_output=True, text=True)

    def test_record_family_vocabulary_is_closed(self):
        self.assertEqual(sorted(COUNTRY.RECORD_FAMILIES), self.FAMILIES)
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            database = Path(tmp) / 'countries'; shutil.copytree(COUNTRY.DATABASE, database)
            profile = json.loads((database / 'PT.json').read_text(encoding='utf-8'))
            profile['sources'][0]['record_families'].append('surnames')
            (database / 'PT.json').write_text(json.dumps(profile), encoding='utf-8')
            self.assertTrue(any('surnames' in e for e in COUNTRY.validate(database)))

    def test_surname_as_family_is_rejected_with_valid_values(self):
        with self.assertRaises(ValueError) as caught: COUNTRY.plan('Portugal', family='Exampleson')
        for family in self.FAMILIES: self.assertIn(family, str(caught.exception))
        result = self.run_cli('sources', 'Portugal', '--family', 'Exampleson')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('record family', result.stderr); self.assertIn('religious', result.stderr)

    def test_text_output_shows_scope_and_filled_queries(self):
        out = self.run_cli('sources', 'Portugal', '--place', 'Vila Exemplo', '--period', '1850').stdout
        self.assertIn('Scope:', out); self.assertIn('Search queries:', out)
        self.assertTrue(any('Vila Exemplo' in line and '1850' in line for line in out.splitlines()), out)
        self.assertIn('Filtered sources:', out)
        other = self.run_cli('sources', 'Spain', '--place', 'Vila Exemplo', '--period', '1850').stdout
        self.assertIn('do not filter', other)
        plain = self.run_cli('sources', 'Portugal').stdout
        self.assertNotIn('do not filter', plain); self.assertNotIn('Filtered sources:', plain)

    def test_family_without_effect_says_so(self):
        brazil = COUNTRY.plan('Brazil', family='military')
        self.assertTrue(any('military' in n and 'no effect' in n for n in brazil['notes']), brazil['notes'])
        useful = COUNTRY.plan('Spain', family='migration')
        self.assertIn('migration', useful['sources'][0]['record_families'])
        none = COUNTRY.plan('Portugal', family='household')
        self.assertEqual(none['sources'], [])
        self.assertTrue(any('No structured source' in n for n in none['notes']), none['notes'])

    def test_unknown_country_text_shows_queries(self):
        out = self.run_cli('sources', 'Angola', '--place', 'Vila Exemplo').stdout
        self.assertIn('Search queries:', out); self.assertIn('Vila Exemplo', out)

    def test_help_explains_filters(self):
        out = self.run_cli('sources', '--help').stdout
        self.assertIn('not a surname', out); self.assertIn('migration', out); self.assertIn('search queries', out)


class StructuredSourceChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sources = Path(self.tmp.name)
        self.data = {
            'code': 'PT',
            'places': {
                'Norte Exemplo': ['Norte Exemplo', 'Vila Exemplo'],
                'Sul Exemplo': ['Sul Exemplo', 'Porto Exemplo'],
            },
            'sources': [
                self.entry('PT-EX-NATIONAL', ['*'], 1911, None, 'civil', 'on_request'),
                self.entry('PT-EX-NORTH', ['Norte Exemplo'], 1700, 1911, 'religious', 'online'),
                self.entry('PT-EX-SOUTH', ['Sul Exemplo'], 1600, 1800, 'religious', 'browser_only'),
            ],
        }
        self.save()
        original = COUNTRY.STRUCTURED_SOURCES
        COUNTRY.STRUCTURED_SOURCES = self.sources
        self.addCleanup(setattr, COUNTRY, 'STRUCTURED_SOURCES', original)

    @staticmethod
    def entry(sid, places, start, end, family, access):
        return {'id': sid, 'name': 'Synthetic register ' + sid, 'places': places,
                'from_year': start, 'to_year': end, 'record_family': family,
                'access': access, 'url': 'https://example.org/archive', 'note': 'Synthetic source, fixture only.'}

    def save(self):
        (self.sources / 'portugal.json').write_text(json.dumps(self.data), encoding='utf-8')

    def ids(self, **filters):
        return [s['id'] for s in COUNTRY.plan('Portugal', limit=20, **filters)['sources']]

    def test_place_filter_matches_coverage_and_national_sources(self):
        self.assertCountEqual(self.ids(place='VILA EXEMPLO, Portugal'), ['PT-EX-NORTH', 'PT-EX-NATIONAL'])
        self.assertCountEqual(self.ids(place='Sul Exemplo'), ['PT-EX-SOUTH', 'PT-EX-NATIONAL'])
        self.assertEqual(self.ids(place='Aldeia Inventada'), ['PT-EX-NATIONAL'])
        self.assertEqual(self.ids(place='Exemplo'), ['PT-EX-NATIONAL'])
        self.assertCountEqual(self.ids(place='Portugal'), ['PT-EX-NORTH', 'PT-EX-SOUTH', 'PT-EX-NATIONAL'])

    def test_region_filter_finds_regional_sources_for_unlisted_village(self):
        self.assertCountEqual(self.ids(region='Sul Exemplo'), ['PT-EX-SOUTH', 'PT-EX-NATIONAL'])
        self.assertCountEqual(self.ids(place='Aldeia Inventada', region='Norte Exemplo'),
                              ['PT-EX-NORTH', 'PT-EX-NATIONAL'])

    def test_region_disambiguates_shared_locality(self):
        self.data['places']['Norte Exemplo'].append('Aldeia Partilhada')
        self.data['places']['Sul Exemplo'].append('Aldeia Partilhada')
        self.save()
        south = ['PT-EX-SOUTH', 'PT-EX-NATIONAL']
        self.assertCountEqual(self.ids(place='Aldeia Partilhada', region='Sul Exemplo'), south)
        self.assertCountEqual(self.ids(place='Aldeia Partilhada, Sul Exemplo'), south)
        self.assertEqual(self.ids(place='Vila Exemplo', region='Sul Exemplo'), ['PT-EX-NATIONAL'])
        self.assertCountEqual(self.ids(place='Aldeia Inventada, Sul Exemplo'), south)

    def test_period_filter_uses_inclusive_overlap(self):
        self.assertCountEqual(self.ids(period='1750'), ['PT-EX-NORTH', 'PT-EX-SOUTH'])
        self.assertCountEqual(self.ids(period='1800-1900'), ['PT-EX-NORTH', 'PT-EX-SOUTH'])
        self.assertCountEqual(self.ids(period='1911'), ['PT-EX-NORTH', 'PT-EX-NATIONAL'])
        self.assertEqual(self.ids(period='1920-1950'), ['PT-EX-NATIONAL'])
        for period in ('1950-1900', 'yesterday', '1850s'):
            with self.subTest(period=period), self.assertRaises(ValueError):
                COUNTRY.plan('Portugal', period=period)

    def test_family_filter_excludes_other_families(self):
        self.assertCountEqual(self.ids(family='religious'), ['PT-EX-NORTH', 'PT-EX-SOUTH'])
        self.assertEqual(self.ids(family='parish'), self.ids(family='religious'))
        self.assertEqual(self.ids(family='civil'), ['PT-EX-NATIONAL'])
        self.assertEqual(self.ids(family='military'), [])

    def test_combined_filters_apply_before_limit(self):
        result = COUNTRY.plan('Portugal', place='Vila Exemplo', period='1850-1920', family='religious', limit=1)
        self.assertEqual([s['id'] for s in result['sources']], ['PT-EX-NORTH'])
        self.assertEqual(result['remaining_source_count'], 0)
        result = COUNTRY.plan('Portugal', place='Sul Exemplo', limit=1)
        self.assertEqual([s['id'] for s in result['sources']], ['PT-EX-SOUTH'])
        self.assertEqual(result['remaining_source_count'], 1)

    def test_unfiltered_and_other_countries_keep_starter_leads(self):
        self.assertEqual(COUNTRY.plan('Portugal')['sources'][0]['id'], 'PT-DIGITARQ')
        other = COUNTRY.plan('Spain', place='Vila Exemplo', period='19th century')
        self.assertIn(COUNTRY.QUERY_NOTE, other['notes'])
        self.assertEqual([s['id'] for s in other['sources']],
                         [s['id'] for s in COUNTRY.plan('Spain')['sources']])

    def test_invalid_structured_data_is_rejected(self):
        changes = [
            ('record_family', 'surnames'), ('access', 'unknown'), ('places', []),
            ('places', ['Unknown area']), ('from_year', '1700'), ('from_year', True),
            ('to_year', 1500), ('url', 'http://example.org/archive'),
            ('id', 'PT-EX-NATIONAL'), ('extra', 'unexpected'),
        ]
        original = json.loads(json.dumps(self.data))
        for field, value in changes:
            with self.subTest(field=field, value=value):
                self.data = json.loads(json.dumps(original))
                self.data['sources'][1][field] = value
                self.save()
                self.assertTrue(COUNTRY.validate())
        self.data = json.loads(json.dumps(original))
        del self.data['sources'][0]['url']
        self.save()
        self.assertTrue(COUNTRY.validate())
        self.data = original
        self.data['code'] = 'ZZ'
        self.save()
        self.assertTrue(COUNTRY.validate())

    def test_shipped_portugal_data_filters_through_front_door(self):
        shipped = ROOT / 'skills/genealogy-origin-source-discovery/references/sources/portugal.json'
        data = json.loads(shipped.read_text(encoding='utf-8'))
        self.assertEqual(data['code'], 'PT')
        result = subprocess.run([sys.executable, str(ROOT / 'genealogy.py'), 'sources', 'Portugal',
                                 '--place', 'Funchal, Madeira', '--period', '1850', '--family', 'parish',
                                 '--limit', '20', '--json'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        found = json.loads(result.stdout)['sources']
        self.assertTrue(found)
        self.assertTrue(all(s['record_family'] == 'religious' for s in found))
        self.assertIn('Madeira', [p for s in found for p in s['places']])
        self.assertNotIn('Açores', [p for s in found for p in s['places']])


class ShippedLocationChecks(unittest.TestCase):
    def setUp(self):
        original = COUNTRY.STRUCTURED_SOURCES
        COUNTRY.STRUCTURED_SOURCES = ROOT / 'skills/genealogy-origin-source-discovery/references/sources'
        self.addCleanup(setattr, COUNTRY, 'STRUCTURED_SOURCES', original)

    def parish(self, **filters):
        return COUNTRY.plan('Portugal', period='1850', family='religious', limit=20, **filters)

    @staticmethod
    def ids(result):
        return [s['id'] for s in result['sources']]

    def test_given_region_resolves_ambiguous_place(self):
        cases = [
            ('Santa Cruz', 'Açores', 'PT-SRC-AZORES-PARISH'),
            ('Santa Cruz', 'Madeira', 'PT-SRC-MADEIRA-PARISH'),
            ('São Miguel', 'Açores', 'PT-SRC-AZORES-PARISH'),
            ('São Miguel', 'Portugal Continental', 'PT-SRC-MAINLAND-PARISH'),
            ('São Vicente', 'Madeira', 'PT-SRC-MADEIRA-PARISH'),
            ('São Vicente', 'Portugal Continental', 'PT-SRC-MAINLAND-PARISH'),
        ]
        for place, region, expected in cases:
            with self.subTest(place=place, region=region):
                result = self.parish(place=place, region=region)
                self.assertEqual(self.ids(result), [expected])
                self.assertFalse(any('ambiguous' in n or 'conflict' in n for n in result['notes']), result['notes'])
                inline = self.parish(place=place + ', ' + region)
                self.assertEqual(self.ids(inline), [expected])
                self.assertFalse(any('ambiguous' in n for n in inline['notes']), inline['notes'])

    def test_ambiguous_place_without_region_warns_and_keeps_all_candidates(self):
        cases = [
            ('Santa Cruz', ['Madeira', 'Açores'], ['PT-SRC-MADEIRA-PARISH', 'PT-SRC-AZORES-PARISH']),
            ('São Miguel', ['Portugal Continental', 'Açores'], ['PT-SRC-MAINLAND-PARISH', 'PT-SRC-AZORES-PARISH']),
            ('São Vicente', ['Portugal Continental', 'Madeira'], ['PT-SRC-MAINLAND-PARISH', 'PT-SRC-MADEIRA-PARISH']),
        ]
        for place, regions, expected in cases:
            with self.subTest(place=place):
                result = self.parish(place=place)
                self.assertCountEqual(self.ids(result), expected)
                warnings = [n for n in result['notes'] if 'ambiguous' in n]
                self.assertEqual(len(warnings), 1, result['notes'])
                for region in regions:
                    self.assertIn(region, warnings[0])
        out = subprocess.run([sys.executable, str(ROOT / 'genealogy.py'), 'sources', 'Portugal',
                              '--place', 'Santa Cruz'], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('ambiguous', out.stdout)
        self.assertIn('Madeira', out.stdout)
        self.assertIn('Açores', out.stdout)
        unique = self.parish(place='Funchal')
        self.assertFalse(any('ambiguous' in n for n in unique['notes']), unique['notes'])

    def test_conflicting_place_and_region_explain_result(self):
        result = COUNTRY.plan('Portugal', place='Madeira', region='Açores', period='1911', family='civil', limit=20)
        self.assertTrue(result['sources'])
        self.assertTrue(all(s['places'] == ['*'] for s in result['sources']))
        notes = [n for n in result['notes'] if 'conflict' in n]
        self.assertEqual(len(notes), 1, result['notes'])
        self.assertNotIn('\n', notes[0])
        self.assertIn('Madeira', notes[0])
        self.assertIn('Açores', notes[0])
        self.assertIn('nationwide', notes[0])

    def test_accent_folding_matches_unaccented_and_accented_places(self):
        plain = self.parish(place='Acores')
        accented = self.parish(place='Açores')
        self.assertEqual(self.ids(accented), ['PT-SRC-AZORES-PARISH'])
        self.assertEqual(self.ids(plain), self.ids(accented))
        self.assertEqual(self.ids(self.parish(region='Acores')), self.ids(accented))


class ShippedCivilChecks(unittest.TestCase):
    def test_civil_sources_include_early_registration(self):
        result = COUNTRY.plan('Portugal', period='1900', family='civil', limit=20)
        self.assertTrue(result['sources'])
        self.assertTrue(all(s['record_family'] == 'civil' for s in result['sources']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
