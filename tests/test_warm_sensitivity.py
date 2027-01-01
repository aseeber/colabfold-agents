import csv
import tempfile
from pathlib import Path
import itertools
import math
import unittest

from benchmarks.warm_sensitivity import summarize
from benchmarks import warm_sensitivity


def rows(tokens, stock, trial, model='example'):
    return [dict(model=model, tokens=tokens, mode=mode, call=i,
                 in_warm_mean=str(int(i > 1)), total_ms=ms)
            for mode, warm in [('stock', stock), ('trial', trial)]
            for i, ms in enumerate((9999, *warm), 1)]


class WarmSensitivity(unittest.TestCase):
    def test_shared_drift_and_separate_models(self):
        data = rows(400, (10, 20), (5, 10)) + rows(200, (1, 1), (1, 1), 'other')
        result = summarize(reversed(data), 'trial')
        self.assertEqual(result['unspecified', 'example'], ([400], (2, 2, 2, 1, 4)))
        self.assertEqual(result['unspecified', 'other'], ([200], (1, 1, 1, 1, 1)))

    def test_exhaustive(self):
        data = rows(200, (3, 8), (5, 4)) + rows(400, (7, 8), (2, 3))
        for row in data:
            del row['model']
        lengths, values = summarize(data, 'trial')['unspecified', 'single-model']
        self.assertEqual(lengths, [200, 400])
        self.assertAlmostEqual(values[0], math.sqrt((11 / 9) * (15 / 5)))
        for offset, choices in [(1, [(3/5, 8/4), (7/2, 8/3)]),
                                (3, [(3/5, 3/4, 8/5, 8/4), (7/2, 7/3, 8/2, 8/3)])]:
            scores = [math.sqrt(x*y) for x, y in itertools.product(*choices)]
            self.assertAlmostEqual(values[offset], min(scores))
            self.assertAlmostEqual(values[offset+1], max(scores))

    def test_sessions_never_cross_pair(self):
        first = [dict(r, session='a') for r in rows(200, (4, 4), (2, 2))]
        second = [dict(r, session='b') for r in rows(200, (8, 8), (2, 2))]
        result = summarize(first + second, 'trial')
        self.assertEqual(result['a', 'example'][1][0], 2)
        self.assertAlmostEqual(result['b', 'example'][1][0], 4)
        with self.assertRaises(ValueError):
            summarize(first[:3] + second[3:], 'trial')

    def test_session_header_with_and_without_bom(self):
        data = rows(200, (4, 4), (2, 2))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'calls.csv'
            for encoding in ('utf-8-sig', 'utf-8'):
                for same in (False, True):
                    with path.open('w', encoding=encoding, newline='') as f:
                        writer = csv.DictWriter(f, ['session', *data[0]])
                        writer.writeheader()
                        for row in data:
                            session = 'a' if same or row['mode'] == 'stock' else 'b'
                            writer.writerow(dict(row, session=session))
                    if same:
                        result = warm_sensitivity.read_csv(path, 'trial', 'stock')
                        self.assertIn(('a', 'example'), result)
                    else:
                        with self.assertRaisesRegex(ValueError, 'incomplete pair'):
                            warm_sensitivity.read_csv(path, 'trial', 'stock')

    def test_duplicate_session_column_cannot_hide_unpaired_runs(self):
        data = rows(200, (4, 4), (2, 2))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'calls.csv'
            with path.open('w', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['session', *data[0], 'session'])
                for row in data:
                    session = 'a' if row['mode'] == 'stock' else 'b'
                    writer.writerow([session, *row.values(), 'same'])
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                warm_sensitivity.read_csv(path, 'trial', 'stock')

    def test_records_must_match_header_width(self):
        data = rows(200, (4, 4), (2, 2))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'calls.csv'
            for suffix in ([], ['extra', 'value'], ['quoted, note']):
                with path.open('w', encoding='utf-8', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([*data[0], 'note'])
                    for row in data:
                        writer.writerow([*row.values(), *suffix])
                with self.subTest(suffix=suffix):
                    if len(suffix) == 1:
                        result = warm_sensitivity.read_csv(path, 'trial', 'stock')
                        self.assertEqual(result['unspecified', 'example'][1][0], 2)
                    else:
                        with self.assertRaisesRegex(ValueError, 'field count'):
                            warm_sensitivity.read_csv(path, 'trial', 'stock')

    def test_invalid_sweeps(self):
        data = rows(200, (3, 8), (5, 4))
        for bad in ([], data[:-1], data[:3], data + data[:1]):
            with self.assertRaises(ValueError):
                summarize(bad, 'trial')
        for change in (dict(call=4), dict(in_warm_mean='0'), dict(total_ms='nan'),
                       dict(total_ms=0), dict(total_ms='inf'), dict(tokens=-1)):
            with self.assertRaises(ValueError):
                summarize(data[:-1] + [dict(data[-1], **change)], 'trial')
        with self.assertRaises(ValueError):
            summarize(data, 'stock')
