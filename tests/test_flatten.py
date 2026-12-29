import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from premd.flatten import flatten


class HeaderTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = os.path.join(directory.name, 'document.md')
        self.observer = Mock()
        plugins = patch('premd.flatten.plugins', observer_plugins=[self.observer])
        plugins.start()
        self.addCleanup(plugins.stop)

    def render(self, lines):
        self.observer.reset_mock()
        with open(self.path, 'w') as stream:
            stream.write('\n'.join(lines))
        self.assertEqual(list(flatten(self.path)), lines)
        return [args for args, _ in self.observer.observe_line.call_args_list]

    def test_header_is_preserved_but_not_observed(self):
        for end in ('---', '...'):
            lines = ['---', 'title: Some words', 'abstract: |', '  ---', end, 'Body']
            self.assertEqual(self.render(lines), [(self.path, 5, 'Body')])

    def test_regular_markdown_is_observed(self):
        for lines in ([], ['---'], ['---', 'No closing marker'],
                      ['Intro', '---', 'Body', '---'], ['---', '', 'Body', '---']):
            expected = [(self.path, i, line) for i, line in enumerate(lines)]
            self.assertEqual(self.render(lines), expected)

    def test_word_count_excludes_metadata(self):
        from premd.plugins.wc import WC

        counter = WC()
        with patch('premd.flatten.plugins', observer_plugins=[counter]):
            self.render(['---', 'title: Some words', '...', 'Two words'])
        self.assertEqual(counter.sections.root.word_count, 2)

    def test_included_file_preserves_source_locations(self):
        child = os.path.join(os.path.dirname(self.path), 'child.md')
        with open(child, 'w') as stream:
            stream.write('---\ntitle: Child\n---\nChild text')
        with open(self.path, 'w') as stream:
            stream.write('/child.md\nMain text')
        self.assertEqual(list(flatten(self.path)),
                         ['---', 'title: Child', '---', 'Child text', 'Main text'])
        self.assertEqual([args for args, _ in self.observer.observe_line.call_args_list],
                         [(child, 3, 'Child text'), (self.path, 1, 'Main text')])
