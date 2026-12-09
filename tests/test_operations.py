"""Complete real sample shifts beyond isolated source or output checks."""
import unittest

from tests.support import card, feed, issue, open_, run, source, take


class TestSampleShift(unittest.TestCase):
    def test_contiguous_collection_on_multiple_open_ribbons(self):
        rows = [open_('track-A', 'left'), open_('track-B', 'left'), open_('ref', 'reference')]
        rows.extend([feed('track-B', card(0, ['X1'])), feed('track-A', card(0, ['Y2', 'Z3'])),
                     feed('track-B', card(1, ['X4'])), feed('ref', card(0, ['X1', 'Y2', 'Z3', 'X4']))])
        rows += take('cart', 0, 4)
        rows.extend([dict(op='rail', name='left', first=0, count=4), dict(op='census', mark=None)])
        values = run(rows)
        self.assertEqual(values[-3]['state'], 'taken')
        self.assertEqual([b['ribbon'] for b in values[-3]['samples']], ['track-B', 'track-A', 'track-A', 'track-B'])
        self.assertEqual([b['card'] for b in values[-3]['samples']], [0, 0, 0, 1])
        self.assertEqual(values[-2]['remaining'], 0)
        self.assertEqual(values[-1]['rails'][0], dict(lane='left', received=4, boxed=4, waiting=0))

    def test_reopen_still_reads_its_actual_card(self):
        origin = card(0, ['R2', 'P99'])
        rows = source('R', 'right', ['R2', 'P99'])
        rows.extend([dict(op='finish', name='R'), open_('R', 'right'),
                     dict(op='delivery', name='R', number=0), dict(op='raw', name='R', start=0, end=len(origin)),
                     dict(op='beads', name='R', first=1, count=6)])
        replies = run(rows)
        self.assertEqual(replies[2]['state'], 'sealed')
        self.assertTrue(replies[3]['sealed'])
        self.assertEqual(replies[4]['raw'], origin)
        self.assertEqual(replies[5]['text'], origin)
        self.assertEqual(replies[6]['range'], [1, 2])
        self.assertEqual(replies[6]['marks'][0]['mark'], 'P99')
        self.assertEqual(replies[6]['marks'][0]['offset'], origin.index('P99'))

    def test_box_specimen_retains_actual_mark_and_source_position(self):
        rows = source('left-stock', 'left', ['L1', 'L2']) + source('reagent-ref', 'reference', ['L1', 'L2'])
        rows += take('test', 0, 2, 'reagent-ref')
        rows.extend([dict(op='specimen', box=0, index=0), dict(op='specimen', box=0, index=1),
                     dict(op='specimen', box=0, index=2), dict(op='specimen', box=1, index=0)])
        values = run(rows)
        self.assertEqual(values[-4]['actual']['ribbon'], 'left-stock')
        self.assertEqual(values[-4]['actual']['mark'], 'L1')
        self.assertEqual(values[-3]['actual']['index'], 1)
        self.assertEqual(values[-3]['expected'], 'L2')
        self.assertEqual(values[-2]['state'], 'outside_box')
        self.assertEqual(values[-1]['state'], 'unknown_box')

    def test_archived_boxes_are_independent_of_later_deliveries(self):
        rows = source('L', 'left', ['P1', 'P1']) + source('ref', 'reference', ['P1'])
        rows += take('first', 0, 1) + [dict(op='box', number=0), feed('L', card(1, ['S2', 'S3']))]
        rows += take('second', 0, 1) + [dict(op='box', number=0), dict(op='box', number=1), dict(op='status')]
        values = run(rows)
        self.assertEqual(values[6], values[-3])
        self.assertEqual(values[-3]['samples'][0]['offset'], 4)
        self.assertEqual(values[-2]['samples'][0]['offset'], 7)
        self.assertEqual(values[-1]['status'][0]['next']['mark'], 'S2')
        self.assertEqual(values[-1]['status'][0]['next']['card'], 1)
        self.assertEqual(values[-1]['status'][0]['remaining'], 2)

    def test_real_large_reference_can_cross_three_source_cards(self):
        marks = ['A1'] * 1024 + ['B2'] * 1023 + ['C300']
        rows = [open_('ref', 'reference')]
        for serial, group in enumerate((marks[:1024], marks[1024:1800], marks[1800:])):
            rows.append(feed('ref', card(serial, group)))
        rows += [issue('full', 0, len(marks)), dict(op='window', job='full', first=2047, count=1),
                 dict(op='sources', job='full'), issue('beyond', 0, 2049)]
        reply = run(rows, 13)
        self.assertEqual(reply[4]['count'], 2048)
        self.assertEqual(reply[5]['cards'], [2])
        self.assertEqual(reply[5]['marks'][0]['mark'], 'C300')
        self.assertEqual([entry['card'] for entry in reply[6]['cards']], [0, 1, 2])
        self.assertEqual(reply[7]['error'], 'count_limit')

    def test_zero_length_query_never_changes_rail(self):
        rows = source('R', 'left', ['A1', 'A9']) + source('ref', 'reference', ['A1'])
        rows.extend([dict(op='rail', name='left', first=2, count=0), dict(op='status'),
                     dict(op='beads', name='R', first=2, count=0), dict(op='specimen', box=0, index=0)])
        rows += take('sample', 0, 1) + [dict(op='status')]
        values = run(rows)
        self.assertEqual(values[4]['beads'], [])
        self.assertEqual(values[5]['status'][0]['next']['mark'], 'A1')
        self.assertEqual(values[6]['range'], [2, 2])
        self.assertEqual(values[7]['state'], 'unknown_box')
        self.assertEqual(values[-1]['status'][0]['next']['mark'], 'A9')
        self.assertEqual(values[-1]['status'][0]['taken'], 1)

    def test_separate_census_for_each_mark_with_same_prefix(self):
        rows = source('L', 'left', ['K1', 'K12']) + source('R', 'right', ['K01'])
        rows += source('ref', 'reference', ['K1', 'K01']) + take('types', 0, 2)
        rows.extend([dict(op='census', mark=mark) for mark in ['K1', 'K12', 'K01']])
        values = run(rows)
        self.assertEqual([entry['received'] for entry in values[-3]['rails']], [1, 0])
        self.assertEqual([entry['waiting'] for entry in values[-2]['rails']], [1, 0])
        self.assertEqual([entry['boxed'] for entry in values[-1]['rails']], [0, 1])
        self.assertEqual([bead['mark'] for bead in values[7]['samples']], ['K1', 'K01'])

    def test_unavailable_reference_waits_for_real_marks_after_failed_quote(self):
        rows = source('L', 'left', ['T4', 'T5']) + source('ref', 'reference', ['T4'])
        rows += take('same', 0, 2)
        rows.extend([dict(op='receipt', job='same'), dict(op='raw', name='ref', start=0, end=6),
                     feed('ref', card(1, ['T5']))])
        rows += take('same', 0, 2)
        values = run(rows)
        self.assertEqual(values[4]['state'], 'waiting_for_stamp')
        self.assertEqual(values[5]['state'], 'unknown_paper')
        self.assertEqual(values[6]['state'], 'missing')
        self.assertEqual(values[7]['text'], '4:0/T4')
        self.assertEqual(values[-1]['order'], ['T4', 'T5'])
        self.assertTrue(values[-1]['matches'])

    def test_reported_physical_offsets_match_actual_input_independently(self):
        original = card(0, ['A3', 'B30']) + card(1, ['C300'])
        rows = [open_('R', 'right'), feed('R', original)]
        rows.extend([dict(op='locate', name='R', position=original.index(marker)) for marker in ['A3', 'B30', 'C300']])
        rows.extend([dict(op='raw', name='R', start=0, end=len(original)),
                     dict(op='beads', name='R', first=0, count=3), dict(op='status')])
        values = run(rows, 2)
        self.assertEqual([entry['card'] for entry in values[2:5]], [0, 0, 1])
        self.assertEqual(values[5]['text'], original)
        for mark in values[6]['marks']:
            self.assertEqual(original[mark['offset']:mark['offset']+len(mark['mark'])], mark['mark'])
        self.assertEqual(values[7]['status'][1]['seen'], 3)

    def test_multiple_stations_leave_first_station_archived(self):
        prepared = source('r', 'right', ['T1', 'T2']) + source('ref', 'reference', ['T1', 'T2'])
        prepared += take('job', 0, 2) + [dict(op='box', number=0)]
        rows = [{**row, 'station': station} for row in prepared for station in ('台左', '台右')]
        rows += [dict(op='status', station='台左'), dict(op='status', station='台右')]
        result = run(rows, 19)
        self.assertEqual(result[::2], result[1::2])
        self.assertEqual(result[-4]['order'], ['T1', 'T2'])
        self.assertEqual(result[-2]['boxes'], 1)
        self.assertEqual(result[-1]['status'][1]['remaining'], 0)

    def test_empty_delivery_does_not_increment_physical_receipts(self):
        text = card(0, ['Q8'])
        rows = [open_('R', 'right'), feed('R', ''), feed('R', text), feed('R', '')]
        rows += [dict(op='delivery', name='R', number=0), dict(op='delivery', name='R', number=1),
                 dict(op='rail', name='right', first=0, count=4)]
        values = run(rows)
        self.assertEqual([row['delivered'] for row in values[1:4]], [0, 1, 0])
        self.assertEqual(values[4]['raw'], text)
        self.assertEqual(values[5]['state'], 'missing')
        self.assertEqual(values[6]['remaining'], 1)
        self.assertEqual(values[6]['beads'][0]['offset'], text.index('Q8'))

    def test_box_collection_ends_at_the_last_real_box(self):
        rows = source('L', 'left', ['A1', 'A1', 'A1']) + source('ref', 'reference', ['A1'])
        for n in range(3):
            rows += take(f'b{n}', 0, 1)
        rows += [dict(op='assortment', first=1, count=5), dict(op='assortment', first=3, count=1),
                 dict(op='specimen', box=2, index=0), dict(op='status')]
        values = run(rows)
        self.assertEqual([row['box'] for row in values[-4]['boxes']], [1, 2])
        self.assertEqual([row['ticket'] for row in values[-4]['boxes']], ['b1', 'b2'])
        self.assertEqual(values[-3]['boxes'], [])
        self.assertEqual(values[-2]['actual']['index'], 2)
        self.assertEqual(values[-1]['status'][0]['taken'], 3)
        self.assertEqual(values[-1]['status'][0]['remaining'], 0)

    def test_source_age_does_not_follow_station_processing_order(self):
        rows = source('early', 'reference', ['N1']) + source('few', 'left', ['N1'])
        rows += [dict(op='status'), *take('observed', 0, 1, 'early'), dict(op='box', number=0)]
        values = run(rows)
        self.assertEqual(values[4]['ribbons'][0]['destination'], 'reference')
        self.assertEqual(values[-1]['samples'][0]['ribbon'], 'few')
        self.assertEqual(values[-1]['samples'][0]['card'], 0)
        self.assertEqual(values[-1]['samples'][0]['offset'], 4)
