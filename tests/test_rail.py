import unittest

from tests.support import ROOT, card, feed, issue, run, source, take


class TestRail(unittest.TestCase):
    def test_sample_provenance(self):
        # TRAP-41: the sample and reference keep different physical cards.
        rows = source('l', 'left', ['A1', 'A1', 'Q9'])
        rows += source('ref', 'reference', ['A1', 'A1']) + take('take', 0, 2)
        rows += [dict(op='receipt', job='take'), dict(op='paper', job='take'),
                 dict(op='compare', job='take'), dict(op='rail', name='left', first=0, count=10)]
        actual = run(rows)
        self.assertEqual(actual[-4]['state'], 'sealed')
        self.assertEqual([bead['index'] for bead in actual[-4]['samples']], [0, 1])
        self.assertEqual([bead['ribbon'] for bead in actual[-3]['marks']], ['ref', 'ref'])
        self.assertEqual([bead['ribbon'] for bead in actual[-4]['samples']], ['l', 'l'])
        self.assertEqual(actual[-2]['matches'], 2)
        self.assertEqual(actual[-1]['beads'][0]['index'], 2)

    def test_impossible_order_leaves_all_at_heads(self):
        rows = source('l', 'left', ['A3', 'B2']) + source('r', 'right', ['A4'])
        rows += source('ref', 'reference', ['A3', 'B9']) + take('absent', 0, 2)
        rows += [dict(op='status'), dict(op='receipt', job='absent'), dict(op='box', number=0)]
        actual = run(rows)
        self.assertEqual(actual[7]['state'], 'held')
        self.assertEqual([rail['next']['mark'] for rail in actual[8]['status']], ['A3', 'A4'])
        self.assertEqual(actual[8]['boxes'], 0)
        self.assertEqual(actual[9]['state'], 'missing')
        self.assertEqual(actual[10]['state'], 'unknown_box')

    def test_stations_keep_same_ribbon_name_independent(self):
        rows = source('S', 'left', ['Q3']) + source('ref', 'reference', ['Q3']) + take('same', 0, 1)
        elsewhere = source('S', 'right', ['Q1']) + source('ref', 'reference', ['Q1']) + take('same', 0, 1)
        values = run(rows + [{**record, 'station': 'elsewhere'} for record in elsewhere])
        self.assertEqual(values[5]['samples'][0]['lane'], 'left')
        self.assertEqual(values[-1]['samples'][0]['lane'], 'right')
        self.assertEqual(values[5]['order'], ['Q3'])
        self.assertEqual(values[-1]['order'], ['Q1'])

    def test_current_head_reports_identity_after_actual_take(self):
        rows = source('l', 'left', ['A1', 'B2', 'C3']) + source('ref', 'reference', ['A1'])
        rows += take('extracted', 0, 1) + [dict(op='status'), dict(op='rail', name='left', first=0, count=1)]
        values = run(rows)
        self.assertEqual(values[5]['remaining'][0]['next']['mark'], 'B2')
        left = values[6]['status'][0]
        self.assertEqual((left['next']['mark'], left['taken'], left['remaining']), ('B2', 1, 2))
        self.assertEqual(values[7]['beads'][0]['index'], 1)

    def test_census_and_assortment_reconcile(self):
        rows = source('ref', 'reference', ['A2', 'B2']) + source('l', 'left', ['A2', 'A2'])
        rows += source('r', 'right', ['B2']) + take('sample', 0, 2)
        rows += [dict(op='census', mark=None), dict(op='census', mark='A2'),
                 dict(op='assortment', first=0, count=2), dict(op='find', mark='A2', limit=3)]
        values = run(rows)
        self.assertEqual(values[-4]['rails'], [dict(lane='left', received=2, boxed=1, waiting=1),
                                              dict(lane='right', received=1, boxed=1, waiting=0)])
        self.assertEqual(values[-3]['rails'][0]['waiting'], 1)
        self.assertEqual(values[-3]['rails'][1]['received'], 0)
        self.assertEqual(values[-2]['boxes'][0]['lanes'], {'left': 1, 'right': 1})
        self.assertEqual(values[-1]['rails'][0]['candidates'][0]['index'], 1)
        self.assertEqual(values[-1]['rails'][1]['candidates'], [])

    def test_repeated_ticket_does_not_take_more(self):
        rows = source('l', 'left', ['A1', 'A1']) + source('ref', 'reference', ['A1'])
        rows += take('same', 0, 1) + [dict(op='pull', job='same'), dict(op='rail', name='left', first=0, count=4)]
        values = run(rows)
        self.assertEqual(values[-2]['state'], 'already_taken')
        self.assertEqual(values[-2]['samples'], values[5]['samples'])
        self.assertEqual(values[-1]['remaining'], 1)
        self.assertEqual(values[-1]['beads'][0]['index'], 1)

    def test_regular_sample_remains_a_real_box(self):
        values = run((ROOT/'sample_data'/'normal.jsonl').read_bytes())
        self.assertEqual(len(values), 9)
        self.assertEqual(values[-1]['state'], 'sealed')
        self.assertTrue(values[-1]['matches'])
        self.assertEqual([sample['lane'] for sample in values[-1]['samples']], ['left', 'left', 'right'])
