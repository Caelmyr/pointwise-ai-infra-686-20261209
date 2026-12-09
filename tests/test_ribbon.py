import unittest

from beadrail.contracts import AssayError
from beadrail.ribbon.card import parse
from beadrail.ribbon.store import Ribbon
from tests.support import card, feed, open_, run, source


class TestRibbon(unittest.TestCase):
    def test_card_offsets(self):
        physical = card(0, ['Z50', 'A1', 'T007'])
        header, body = physical.split(':', 1)
        measured = parse('west', 0, 200, header+':', body)
        self.assertEqual(measured.raw, physical)
        self.assertEqual(measured.offset, 200)
        self.assertEqual([bead.offset for bead in measured.beads], [205, 209, 212])
        self.assertEqual([bead.mark for bead in measured.beads], ['Z50', 'A1', 'T007'])

    def test_bad_serial_holds_prior_delivery(self):
        # TRAP-57: wrong card number rejects the entire feed after a valid prefix.
        original = card(0, ['A1', 'B2'])
        rows = [open_('R', 'left'), feed('R', original), feed('R', card(1, ['A9']) + card(4, ['T2'])),
                dict(op='card', name='R', number=0), dict(op='rail', name='left', first=0, count=4),
                feed('R', card(1, ['T2'])), dict(op='delivery', name='R', number=1)]
        values = run(rows)
        self.assertEqual(values[2]['error'], 'card_order')
        self.assertEqual(values[3]['raw'], original)
        self.assertEqual([mark['mark'] for mark in values[4]['beads']], ['A1', 'B2'])
        self.assertEqual(values[5]['delivered'], 1)
        self.assertEqual(values[6]['first_card'], 1)
        self.assertEqual(values[6]['start'], len(original))

    def test_largest_card(self):
        # TRAP-23: the longest physical card includes an actual terminal mark.
        stamps = ['A123'] * 818 + ['Z123']
        self.assertEqual(len(card(0, stamps).split(':')[1]), 4096)
        rows = source('maximum', 'reference', stamps)
        rows += [dict(op='card', name='maximum', number=0), dict(op='beads', name='maximum', first=818, count=2)]
        actual = run(rows, 5)
        self.assertEqual(actual[1]['delivered'], 819)
        self.assertEqual(actual[-2]['marks'][-1]['mark'], 'Z123')
        self.assertEqual(actual[-2]['marks'][-1]['offset'], 4097)
        self.assertEqual(actual[-1]['count'], 1)

    def test_one_feed_with_several_cards(self):
        first, second = card(0, ['K3']), card(1, ['J2', 'K3'])
        rows = [open_('R', 'right'), feed('R', first+second), dict(op='card', name='R', number=1),
                dict(op='delivery', name='R', number=0), dict(op='rail', name='right', first=0, count=6)]
        actual = run(rows)
        self.assertEqual(actual[1]['delivered'], 3)
        self.assertEqual(actual[2]['offset'], len(first))
        self.assertEqual(actual[3]['raw'], first+second)
        self.assertEqual(actual[3]['card_count'], 2)
        self.assertEqual([bead['card'] for bead in actual[4]['beads']], [0, 1, 1])

    def test_raw_slice_and_lookup(self):
        first, second = card(0, ['K3']), card(1, ['J2', 'K3'])
        rows = [open_('R', 'left'), feed('R', first+second), dict(op='locate', name='R', position=len(first)+2),
                dict(op='raw', name='R', start=len(first), end=len(first+second)),
                dict(op='locate', name='R', position=len(first+second)), dict(op='card', name='R', number=2)]
        values = run(rows)
        self.assertEqual(values[2]['raw'], second)
        self.assertEqual(values[3]['text'], second)
        self.assertEqual(values[4]['error'], 'outside_tape')
        self.assertEqual(values[5]['state'], 'waiting')

    def test_sealed_lane_and_immutable_destination(self):
        rows = source('signed', 'left', ['X5']) + [dict(op='finish', name='signed'), feed('signed', card(1, ['D9'])),
                open_('signed', 'reference'), dict(op='ribbon', name='signed'), dict(op='status')]
        values = run(rows)
        self.assertEqual(values[2]['state'], 'sealed')
        self.assertEqual(values[3]['error'], 'sealed')
        self.assertEqual(values[4]['error'], 'destination_locked')
        self.assertEqual(values[5]['destination'], 'left')
        self.assertEqual(values[6]['status'][0]['remaining'], 1)

    def test_card_contract_errors(self):
        for payload, reason in (('bad', 'bad_card_number'), ('01/A1', 'bad_card_number'), ('2/A1', 'card_order'),
                                ('0/A', 'bad_stamp'), ('0/A1,', 'bad_stamp'), ('0/a1', 'bad_stamp')):
            with self.subTest(payload=payload), self.assertRaisesRegex(AssayError, reason):
                parse('R', 0, 0, f'{len(payload)}:', payload)
        with self.assertRaisesRegex(AssayError, 'bad_fragment'):
            Ribbon('R', 'left').prepare('印记')
