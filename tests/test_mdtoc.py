import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import mdtoc


class SlugifyTest(unittest.TestCase):
    def test_spaces_and_case(self):
        self.assertEqual(mdtoc.slugify('Hello World'), 'hello-world')

    def test_punctuation(self):
        self.assertEqual(mdtoc.slugify('API: v2!'), 'api-v2')


class HeadingTest(unittest.TestCase):
    def test_collects_atx_headings(self):
        lines = ['# Title\n', 'text\n', '## Details\n']
        headings = mdtoc.iter_headings(lines)
        self.assertEqual([(h.level, h.title) for h in headings], [(1, 'Title'), (2, 'Details')])

    def test_skips_fenced_code(self):
        lines = ['# Title\n', '```md\n', '## Not a heading\n', '```\n', '## Real\n']
        headings = mdtoc.iter_headings(lines)
        self.assertEqual([h.title for h in headings], ['Title', 'Real'])

    def test_numbers_duplicate_anchors(self):
        lines = ['# One\n', '# One\n', '# One\n']
        headings = mdtoc.iter_headings(lines)
        self.assertEqual([h.anchor for h in headings], ['one', 'one-1', 'one-2'])


class TocTest(unittest.TestCase):
    def test_indents_by_heading_level(self):
        headings = [
            mdtoc.Heading(1, 'Intro', 'intro'),
            mdtoc.Heading(3, 'Deep', 'deep'),
            mdtoc.Heading(2, 'Next', 'next'),
        ]
        self.assertEqual(
            mdtoc.build_toc(headings),
            '- [Intro](#intro)\n    - [Deep](#deep)\n  - [Next](#next)',
        )

    def test_empty_headings(self):
        self.assertEqual(mdtoc.build_toc([]), '')


class RefreshTest(unittest.TestCase):
    def test_replaces_existing_block(self):
        text = '# Guide\n<!-- TOC -->\n- [Old](#old)\n<!-- /TOC -->\n## New\n'
        updated, changed = mdtoc.refresh_text(text)
        self.assertTrue(changed)
        self.assertIn('- [Guide](#guide)', updated)
        self.assertIn('  - [New](#new)', updated)
        self.assertNotIn('Old', updated)

    def test_reports_current_block(self):
        text = '# Guide\n<!-- TOC -->\n- [Guide](#guide)\n<!-- /TOC -->\n'
        _, changed = mdtoc.refresh_text(text)
        self.assertFalse(changed)

    def test_missing_markers_raise(self):
        with self.assertRaises(ValueError):
            mdtoc.refresh_text('# Guide\n')


class CliTest(unittest.TestCase):
    def test_check_returns_one_for_stale_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'README.md'
            path.write_text('# Guide\n<!-- TOC -->\n<!-- /TOC -->\n## Next\n', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = mdtoc.run(mdtoc.parse_args([str(path), '--check']))
            self.assertEqual(code, 1)
            self.assertIn('stale', output.getvalue())

    def test_write_updates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'README.md'
            path.write_text('# Guide\n<!-- TOC -->\n<!-- /TOC -->\n## Next\n', encoding='utf-8')
            code = mdtoc.run(mdtoc.parse_args([str(path)]))
            self.assertEqual(code, 0)
            self.assertIn('  - [Next](#next)', path.read_text(encoding='utf-8'))

    def test_missing_markers_return_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'README.md'
            path.write_text('# Guide\n', encoding='utf-8')
            error = io.StringIO()
            with redirect_stderr(error):
                code = mdtoc.run(mdtoc.parse_args([str(path)]))
            self.assertEqual(code, 2)
            self.assertIn('missing', error.getvalue())


if __name__ == '__main__':
    unittest.main()
