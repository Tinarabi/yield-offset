import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class Report(unittest.TestCase):
    def test_numbers_follow_from_results(self):
        done = subprocess.run([sys.executable, 'report/quoted.py', '--check'], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_headline_numbers(self):
        saved = json.loads((HERE/'report/numbers.json').read_text())['numbers']
        records, declined, accepted = saved['moved']['text'].split(', ')[:3]
        price = saved['family complete, coarse load']['text'].split(', ')[1]
        for name in ('README.md', 'article.md', 'report/report.md', 'report/summary.md'):
            text = (HERE/name).read_text()
            for part in (records, declined, accepted, f'{price} of 200', saved['rounded 2']['text'].split(', ')[1]):
                self.assertIn(part, text, name)
            self.assertIn('simulat', text.lower())

    def test_links_and_figures(self):
        for path in (HERE/'README.md', HERE/'article.md', *(HERE/'report').glob('*.md'), HERE/'report/data/DATA.md'):
            for link in re.findall(r'\]\(([^)#]+)\)', path.read_text()):
                if not link.startswith('http'):
                    self.assertTrue((path.parent/link).exists(), f'{path.name}: {link}')

    def test_article_figures_share_a_table(self):
        shown = ''.join((HERE/name).read_text() for name in ('article.md', 'README.md', 'report/summary.md'))
        for path in (HERE/'report/figures').glob('a[0-9]*.svg'):
            number = path.stem[1:3]
            self.assertTrue(list((HERE/'report/data').glob(number+'-*.csv')) or list((HERE/'report/figures').glob(number+'-*.excalidraw')), path.name)
            self.assertIn(path.stem, shown)

    def test_specimen_table_follows_the_saved_decisions(self):
        import csv
        saved = json.loads((HERE/'measured/start.json').read_text())
        with (HERE/'report/data/18-specimens.csv').open() as stream:
            table = list(csv.DictReader(stream))
        self.assertEqual(len(table), 3*saved['specimens'])
        for row in table:
            decision = next(r for r in saved['results'] if r['id'] == row['specimen'])['decisions'][row['ratio']]
            self.assertEqual((row['earlier_rule'], row['with_start_check']), (decision['before'], decision['after']))


if __name__ == '__main__':
    unittest.main()
