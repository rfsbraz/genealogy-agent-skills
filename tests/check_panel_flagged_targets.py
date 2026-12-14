#!/usr/bin/env python3
"""By default the four-method panel only includes crucial and uncertain words
from the quick pass; a full pass is opt-in for an entry or batch.

Deterministic: synthetic pages drawn here, no model calls, no network, no family data.
"""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from panel_support import PACKETS

SKILL = Path(PACKETS.__file__).resolve().parents[1] / 'SKILL.md'


def page(folder, name='page1.png', size=(400, 160)):
    image = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(image)
    for x in range(0, size[0], 7):
        draw.line((x, 0, x, size[1] - 1), fill=(200, 200, 210))
    draw.text((20, 40), 'alpha   beta   gamma', fill='black')
    image.save(folder / name)
    return name


def batch_spec(folder):
    name = page(folder)
    base = {'page': 1, 'target_at_line_start': True,
            'line_bbox_original': [20, 30, 380, 80],
            'context_bbox_original': [0, 0, 400, 160],
            'same_hand_samples': [{'source_id': 'S', 'page': 1, 'sample_id': 'E1',
                                   'bbox_original': [200, 90, 330, 120]}]}
    targets = [
        dict(base, region_id='R-crucial', bbox_original=[80, 40, 130, 70]),
        dict(base, region_id='R-uncertain', bbox_original=[140, 40, 190, 70]),
        dict(base, region_id='R-confident', bbox_original=[200, 40, 250, 70]),
    ]
    return {'schema_version': '1.2', 'source_id': 'S', 'round': 1, 'script': 'Latin',
            'pages': [{'source_id': 'S', 'page': 1, 'image': name,
                       'sha256': hashlib.sha256((folder / name).read_bytes()).hexdigest(),
                       'source_locator': 'Synthetic source page 1'}],
            'targets': targets,
            'quick_pass': {'crucial': ['R-crucial'], 'uncertain': ['R-uncertain']}}


def region_ids(out, manifest):
    ids = {}
    for method, packet in manifest['packets'].items():
        payload = json.loads((out / packet['inputs']).read_text(encoding='utf-8'))
        ids[method] = [row['region_id'] for row in payload['targets']]
    return ids


class FlaggedTargetSelection(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.p = Path(self.temp.name)
        self.spec = batch_spec(self.p)

    def tearDown(self):
        self.temp.cleanup()

    def test_default_build_keeps_only_crucial_and_uncertain_words(self):
        out = self.p / 'flagged'
        manifest = PACKETS.build(self.spec, self.p, out)
        expected = ['R-crucial', 'R-uncertain']
        ids = region_ids(out, manifest)
        self.assertEqual(set(ids), set('ABCD'))
        for method, regions in ids.items():
            with self.subTest(method=method):
                self.assertEqual(regions, expected)
        self.assertEqual([row['region_id'] for row in manifest['review_regions']], expected)
        self.assertNotIn('R-confident', {row['region_id'] for row in manifest['review_regions']})

    def test_opt_in_full_pass_includes_every_target_in_the_batch(self):
        self.spec['full_four_method_pass'] = True
        out = self.p / 'full'
        manifest = PACKETS.build(self.spec, self.p, out)
        expected = ['R-crucial', 'R-uncertain', 'R-confident']
        ids = region_ids(out, manifest)
        for method, regions in ids.items():
            with self.subTest(method=method):
                self.assertEqual(regions, expected)
        self.assertEqual([row['region_id'] for row in manifest['review_regions']], expected)

    def test_skill_covers_default_flagged_and_opt_in_full_pass(self):
        text = SKILL.read_text(encoding='utf-8')
        self.assertIn('crucial and uncertain words', text)
        self.assertIn('quick pass', text)
        self.assertIn('opt in to a full four-method pass', text)
        self.assertIn('entry or batch', text)
        execute = text.split('## Execute and reconcile', 1)[1].split('\n## ', 1)[0]
        self.assertIn('crucial and uncertain', execute)
        self.assertIn('opt in to a full four-method pass', execute)


class FlaggedTargetSelectionErrors(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.p = Path(self.temp.name)
        self.spec = batch_spec(self.p)

    def tearDown(self):
        self.temp.cleanup()

    def test_legacy_spec_without_quick_pass_keeps_supplied_targets(self):
        del self.spec['quick_pass']
        out = self.p / 'legacy'
        manifest = PACKETS.build(self.spec, self.p, out)
        expected = ['R-crucial', 'R-uncertain', 'R-confident']
        ids = region_ids(out, manifest)
        for method, regions in ids.items():
            with self.subTest(method=method):
                self.assertEqual(regions, expected)


    def test_explicit_null_quick_pass_is_rejected(self):
        self.spec['quick_pass'] = None
        self.spec['full_four_method_pass'] = False
        out = self.p / 'null'
        with self.assertRaisesRegex(ValueError, 'quick_pass'):
            PACKETS.build(self.spec, self.p, out)
        self.assertFalse(out.exists(), 'a rejected build left an output directory')

if __name__ == '__main__':
    unittest.main(verbosity=2)
