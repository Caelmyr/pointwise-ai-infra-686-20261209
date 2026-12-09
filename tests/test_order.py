import unittest

from tests.support import card, feed, issue, run, source, take


class TestOrder(unittest.TestCase):
    def test_reference_has_no_lane_samples(self):
        rows = source('ref', 'reference', ['A1', 'C12']) + take('paper', 0, 2)
        rows += [dict(op='compare', job='paper'), dict(op='status')]
        actual = run(rows)
        self.assertEqual(actual[2]['state'], 'issued')
        self.assertEqual(actual[3]['state'], 'held')
        self.assertEqual(actual[4]['state'], 'waiting')
        self.assertEqual(actual[5]['boxes'], 0)
        self.assertEqual([rail['seen'] for rail in actual[5]['status']], [0, 0])

    def test_open_ticket_grows_only_until_issued(self):
        rows = source('ref', 'reference', ['L5']) + [issue('proof', 0, 2), feed('ref', card(1, ['L6']))]
        rows += [issue('proof', 0, 2), feed('ref', card(2, ['X7'])), issue('proof', 1, 2),
                 dict(op='paper', job='proof'), dict(op='window', job='proof', first=0, count=2)]
        result = run(rows)
        self.assertEqual(result[2]['state'], 'waiting_for_stamp')
        self.assertEqual(result[4]['state'], 'issued')
        self.assertEqual(result[6]['state'], 'different_paper')
        self.assertEqual(result[7]['marks'], result[4]['marks'])
        self.assertEqual(result[8]['cards'], [0, 1])

    def test_no_reference_ticket_for_lane(self):
        rows = source('ref', 'right', ['L1']) + [issue('bad', 0, 1), dict(op='paper', job='bad')]
        values = run(rows)
        self.assertEqual(values[2]['error'], 'reference_required')
        self.assertEqual(values[3]['state'], 'unknown_paper')

    def test_reference_card_span(self):
        rows = source('ref', 'reference', ['R2', 'P3']) + [feed('ref', card(1, ['K8', 'A9']))]
        rows += [issue('crossing', 1, 3), dict(op='sources', job='crossing'),
                 dict(op='window', job='crossing', first=1, count=2),
                 dict(op='window', job='crossing', first=3, count=1)]
        result = run(rows)
        self.assertEqual([row['card'] for row in result[4]['cards']], [0, 1])
        self.assertEqual([mark['mark'] for mark in result[5]['marks']], ['K8', 'A9'])
        self.assertEqual(result[5]['cards'], [1])
        self.assertEqual(result[6]['state'], 'outside_ticket')

    def test_invalid_ticket_bounds_are_local(self):
        rows = source('ref', 'reference', ['T14'])
        rows += [issue('bad1', -1, 1), issue('bad2', 0, False), issue('good', 0, 1),
                 dict(op='window', job='good', first=1, count=0), dict(op='sources', job='bad1')]
        actual = run(rows)
        self.assertEqual(actual[2]['error'], 'outside_ribbon')
        self.assertEqual(actual[3]['error'], 'count_limit')
        self.assertEqual(actual[4]['state'], 'issued')
        self.assertEqual(actual[5]['marks'], [])
        self.assertEqual(actual[6]['state'], 'unknown_paper')

    def test_audit_records_waits_and_real_good_boxes(self):
        rows = source('ref', 'reference', ['A1', 'B2']) + source('feed', 'left', ['A1'])
        rows += take('finished', 0, 1) + take('pending', 1, 1) + [dict(op='audit')]
        values = run(rows)
        self.assertEqual(values[-1]['audit']['pending'], [dict(job='pending', size=1)])
        self.assertEqual(values[-1]['audit']['accurate'], [dict(job='finished', box=0, size=1)])
        self.assertEqual(values[-1]['audit']['different'], [])
